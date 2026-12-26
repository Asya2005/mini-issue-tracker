"""Спільні перевірки предикатів фільтрації (мікроексперимент ЛР2, крок 6).

Логіка однакова для status і priority: None — не фільтрувати; інакше точне порівняння;
вхід не змінюється.
"""

import copy

import pytest

from app.services import matches_priority, matches_status

ISSUE = {"id": 1, "title": "t", "description": "", "status": "OPEN",
         "priority": "high", "assignee_id": None, "created_at": "x"}

CASES = [
    (matches_status, "status", "OPEN", "CLOSED", "open"),
    (matches_priority, "priority", "high", "low", "High"),
]


@pytest.mark.parametrize("fn, field, same, other, wrong_case", CASES)
def test_none_means_no_filter(fn, field, same, other, wrong_case):
    assert fn(ISSUE, None) is True


@pytest.mark.parametrize("fn, field, same, other, wrong_case", CASES)
def test_exact_match(fn, field, same, other, wrong_case):
    assert fn(ISSUE, same) is True
    assert fn(ISSUE, other) is False


@pytest.mark.parametrize("fn, field, same, other, wrong_case", CASES)
def test_case_sensitive(fn, field, same, other, wrong_case):
    assert fn(ISSUE, wrong_case) is False


@pytest.mark.parametrize("fn, field, same, other, wrong_case", CASES)
def test_input_not_mutated(fn, field, same, other, wrong_case):
    original = copy.deepcopy(ISSUE)
    fn(ISSUE, same)
    fn(ISSUE, other)
    assert ISSUE == original
