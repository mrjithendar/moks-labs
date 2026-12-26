"""The order around the model. Needs pytest only."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from rank import Row, order, window  # noqa: E402


def ids(rows):
    return [r.id for r in rows]


def test_one_document_cannot_fill_the_window():
    rows = [Row(f"a{i}", "guide", f"text {i}", str(i)) for i in range(6)] + [Row("b", "runbook", "other", "b")]
    chosen, rest = window(rows, 5)
    assert ids(chosen) == ["a0", "a1", "a2", "a3", "b"] and ids(rest) == ["a4", "a5"]


def test_an_exact_repeat_is_left_out():
    chosen, rest = window([Row("a", "one", "same", "h"), Row("b", "two", "same", "h")], 5)
    assert ids(chosen) == ["a"] and ids(rest) == ["b"]


def test_the_model_decides_the_order():
    rows = [Row("a", "one", "x"), Row("b", "two", "y")]
    assert ids(order("why is it slow", rows, [], {"a": 0.1, "b": 2.0})) == ["b", "a"]


def test_an_identifier_from_the_question_stays_in_front():
    rows = [Row("a", "one", "general advice"), Row("b", "two", "what OOMKilled means")]
    assert ids(order("pod was OOMKilled", rows, [], {"a": 9.0, "b": -3.0})) == ["b", "a"]


def test_an_outdated_passage_never_passes_a_current_one():
    rows = [Row("old", "one", "x", status="superseded"), Row("new", "two", "y")]
    assert ids(order("how to upgrade", rows, [], {"old": 9.0, "new": 0.0})) == ["new", "old"]


def test_without_scores_the_order_of_search_stands():
    rows = [Row("a", "one", "x"), Row("b", "two", "y")]
    assert ids(order("anything", rows, [Row("c", "three", "z")], None)) == ["a", "b", "c"]
