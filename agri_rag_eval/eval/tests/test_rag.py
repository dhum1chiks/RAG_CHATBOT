"""Unit tests for RAG evaluation utilities."""
from __future__ import annotations

import pytest

from eval.harnesses.rag_eval import _precision_recall, _mrr


class TestPrecisionRecall:
    def test_perfect_retrieval(self):
        retrieved = ["a", "b", "c"]
        relevant  = ["a", "b", "c"]
        p, r = _precision_recall(retrieved, relevant)
        assert p == pytest.approx(1.0)
        assert r == pytest.approx(1.0)

    def test_no_relevant_retrieved(self):
        p, r = _precision_recall(["x", "y"], ["a", "b"])
        assert p == 0.0
        assert r == 0.0

    def test_partial_overlap(self):
        p, r = _precision_recall(["a", "b", "x"], ["a", "b", "c"])
        assert p == pytest.approx(2 / 3)
        assert r == pytest.approx(2 / 3)

    def test_empty_retrieved(self):
        p, r = _precision_recall([], ["a", "b"])
        assert p == 0.0
        assert r == 0.0

    def test_empty_relevant(self):
        p, r = _precision_recall(["a"], [])
        assert p == 0.0
        assert r == 0.0

    def test_more_retrieved_than_relevant(self):
        p, r = _precision_recall(["a", "b", "c", "d"], ["a", "b"])
        assert p == pytest.approx(0.5)
        assert r == pytest.approx(1.0)


class TestMRR:
    def test_first_hit(self):
        assert _mrr(["a", "b", "c"], ["a"]) == pytest.approx(1.0)

    def test_second_hit(self):
        assert _mrr(["x", "a", "b"], ["a"]) == pytest.approx(0.5)

    def test_third_hit(self):
        assert _mrr(["x", "y", "a"], ["a"]) == pytest.approx(1 / 3)

    def test_no_hit(self):
        assert _mrr(["x", "y", "z"], ["a"]) == 0.0

    def test_empty_retrieved(self):
        assert _mrr([], ["a"]) == 0.0
