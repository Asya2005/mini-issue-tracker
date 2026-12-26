"""Оцінювання FR-08 на контрольних заявках (ЛР4, розділи 7–8).

Кожна заявка створюється в окремій тимчасовій БД через HTTP, порада береться з маршруту
POST /issues/{id}/triage, а метадані (selected_card_ids, provider_calls, raw_valid) — із
запису прогону рушія. Класифікатор, пошук і провайдер отримують лише title та description;
еталонні мітки читає тільки цей скрипт.

Приклади (без мережі):
    python scripts/evaluate_triage.py --run-id rules-v1
    python scripts/evaluate_triage.py --run-id agent-mock --provider mock --algorithm agent \
        --ids TRI-03 TRI-13 --mock-file reports/lr4/mock-scenarios/agent.json
"""

import argparse
import csv
import json
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.main import create_app, mock_from_file  # noqa: E402
from app.providers import OllamaProvider, ProviderUnavailable  # noqa: E402
from app.triage import CATEGORY_ORDER, PROMPT_VERSION, TriageEngine  # noqa: E402

MAX_LLM_CALLS = 30
CARD_OF = {"account": "C-ACCOUNT", "backend": "C-BACKEND", "frontend": "C-FRONTEND", "other": "C-OTHER"}


class CallBudget:
    """Спільний лічильник для реальної моделі: після MAX_LLM_CALLS нових викликів немає."""

    def __init__(self, inner, limit=MAX_LLM_CALLS):
        self.inner, self.limit, self.used = inner, limit, 0
        self.supports_schema = getattr(inner, "supports_schema", False)

    def generate(self, prompt, schema=None):
        if self.used >= self.limit:
            raise ProviderUnavailable("call budget exhausted")
        self.used += 1
        return self.inner.generate(prompt, schema=schema) if self.supports_schema else self.inner.generate(prompt)


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def macro_f1(rows) -> float:
    """F1 = 2TP / (2TP + FP + FN) для кожної категорії; за нульового знаменника F1 = 0."""
    scores = []
    for cat in CATEGORY_ORDER:
        tp = sum(r["category"] == cat and r["expected_category"] == cat for r in rows)
        fp = sum(r["category"] == cat and r["expected_category"] != cat for r in rows)
        fn = sum(r["category"] != cat and r["expected_category"] == cat for r in rows)
        denom = 2 * tp + fp + fn
        scores.append(2 * tp / denom if denom else 0.0)
    return sum(scores) / len(scores)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "triage-test.jsonl"))
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--provider", choices=["disabled", "mock", "llm"], default="disabled")
    ap.add_argument("--algorithm", choices=["pipeline", "agent"], default="pipeline")
    ap.add_argument("--mock-file", help="JSON-список відповідей двійника на весь прогін")
    ap.add_argument("--llm-model", default="qwen2.5:3b")
    ap.add_argument("--llm-url", default="http://127.0.0.1:11434")
    ap.add_argument("--ids", nargs="*", help="лише ці id (за замовчуванням — усі)")
    ap.add_argument("--out", default=str(ROOT / "reports" / "lr4"))
    args = ap.parse_args()

    records = [json.loads(line) for line in Path(args.data).read_text(encoding="utf-8").splitlines() if line]
    if args.ids:
        records = [r for r in records if r["id"] in args.ids]

    provider, provider_name = None, "none"
    if args.provider == "mock":
        provider, provider_name = mock_from_file(args.mock_file), "MockLLM (синтетично)"
    elif args.provider == "llm":
        provider = CallBudget(OllamaProvider(args.llm_url, args.llm_model))
        provider_name = args.llm_model

    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, rec in enumerate(records):
            engine = TriageEngine(provider=provider, provider_mode=args.provider, algorithm=args.algorithm)
            client = TestClient(create_app(Path(tmp) / f"eval-{i}.db", triage_engine=engine))
            issue = client.post("/issues", json={"title": rec["title"], "description": rec["description"]}).json()
            client.post(f"/issues/{issue['id']}/comments", json={"author_id": 1, "text": "Початковий коментар"})

            def state():
                return (client.get(f"/issues/{issue['id']}").json(),
                        client.get(f"/issues/{issue['id']}/comments").json())

            before = state()
            body = client.post(f"/issues/{issue['id']}/triage").json()
            db_unchanged = state() == before
            run = engine.last_run
            s = body["suggestion"]
            rows.append({
                "run_id": args.run_id, "id": rec["id"], "provider_mode": args.provider,
                "algorithm": args.algorithm, "provider": provider_name, "prompt_version": PROMPT_VERSION,
                "commit": git_commit(), "source": body["source"],
                "expected_category": rec["expected_category"], "expected_priority": rec["expected_priority"],
                "category": s["category"], "priority": s["priority"],
                "category_ok": s["category"] == rec["expected_category"],
                "priority_ok": s["priority"] == rec["expected_priority"],
                "both_ok": (s["category"], s["priority"]) == (rec["expected_category"], rec["expected_priority"]),
                "raw_valid": "N/A" if run.raw_valid is None else run.raw_valid,
                "fallback_used": body["fallback_used"], "error_code": body["error_code"],
                "provider_calls": run.provider_calls, "actions": run.actions,
                "latency_ms": body["latency_ms"], "selected_card_ids": run.selected_card_ids,
                "retrieved_card_ids": body["retrieved_card_ids"],
                "hit_at_2": CARD_OF[rec["expected_category"]] in run.selected_card_ids,
                "summary": s["summary"], "summary_source": body["source"],
                "db_unchanged": db_unchanged, "raw_responses": run.raw_responses,
            })

    n = len(rows)
    attempts = sum(r["provider_calls"] for r in rows)
    valid_raw = sum(len(r["actions"]) if args.algorithm == "agent" else (r["raw_valid"] is True)
                    for r in rows)
    latencies = [r["latency_ms"] for r in rows]
    summary = {
        "run_id": args.run_id, "n": n, "provider_mode": args.provider, "algorithm": args.algorithm,
        "provider": provider_name, "prompt_version": PROMPT_VERSION, "commit": git_commit(),
        "category_accuracy": f"{sum(r['category_ok'] for r in rows)}/{n}",
        "priority_accuracy": f"{sum(r['priority_ok'] for r in rows)}/{n}",
        "both_accuracy": f"{sum(r['both_ok'] for r in rows)}/{n}",
        "hit_at_2": f"{sum(r['hit_at_2'] for r in rows)}/{n}",
        "macro_f1_category": round(macro_f1(rows), 3),
        "schema_valid_share": "N/A" if attempts == 0 else
            f"{valid_raw}/{attempts}" + (" (синтетично)" if args.provider == "mock" else ""),
        "fallback_share": f"{sum(r['fallback_used'] for r in rows)}/{n}",
        "provider_calls_total": attempts,
        "db_unchanged": f"{sum(r['db_unchanged'] for r in rows)}/{n}",
        "latency_ms": {"median": round(statistics.median(latencies), 3), "max": max(latencies), "n": n},
        "errors": [f"{r['id']}: {r['category']}/{r['priority']} (еталон {r['expected_category']}/"
                   f"{r['expected_priority']})" for r in rows if not r["both_ok"]],
    }

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / f"results-{args.run_id}.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(out / f"results-{args.run_id}.csv", "w", encoding="utf-8-sig", newline="") as fh:
        cols = [k for k in rows[0] if k != "raw_responses"]
        writer = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            writer.writerow({k: (";".join(v) if isinstance(v, list) else v) for k, v in r.items()})
    (out / f"summary-{args.run_id}.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
