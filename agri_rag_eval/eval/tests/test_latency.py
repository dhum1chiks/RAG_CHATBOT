"""Unit tests for latency evaluation utilities."""
from __future__ import annotations

import math
import pytest

from eval.harnesses.latency_eval import _ci_95, _summarise
from eval.http_client import StreamingTimer


class TestCI95:
    def test_single_value(self):
        lo, hi = _ci_95([5.0])
        assert lo == hi == 5.0

    def test_identical_values(self):
        lo, hi = _ci_95([2.0, 2.0, 2.0])
        assert lo == pytest.approx(2.0)
        assert hi == pytest.approx(2.0)

    def test_spread_values(self):
        lo, hi = _ci_95([1.0, 2.0, 3.0, 4.0, 5.0])
        assert lo < 3.0 < hi  # mean is 3; CI should bracket it

    def test_interval_is_symmetric(self):
        vals = [1.0, 2.0, 3.0]
        lo, hi = _ci_95(vals)
        mean = sum(vals) / len(vals)
        assert abs((mean - lo) - (hi - mean)) < 1e-9


class TestSummarise:
    def _make_entry(self, ttft, inter, e2e, tokens):
        return {"ttft_s": ttft, "inter_token_s": inter, "end_to_end_s": e2e, "token_count": tokens}

    def test_basic_summary(self):
        entries = [self._make_entry(1.0, 0.1, 5.0, 50)] * 5
        s = _summarise(entries)
        assert s["ttft_mean_s"] == pytest.approx(1.0)
        assert s["e2e_mean_s"] == pytest.approx(5.0)
        assert s["avg_tokens_per_response"] == pytest.approx(50.0)
        assert s["throughput_tokens_per_s"] == pytest.approx(50.0 / 5.0)

    def test_none_entries_skipped(self):
        entries = [
            self._make_entry(None, None, None, 0),
            self._make_entry(1.0, 0.05, 3.0, 30),
        ]
        s = _summarise(entries)
        assert s["valid_trials"] == 1
        assert s["ttft_mean_s"] == pytest.approx(1.0)

    def test_empty_entries(self):
        s = _summarise([self._make_entry(None, None, None, 0)])
        assert s["valid_trials"] == 0
        assert s["throughput_tokens_per_s"] is None


class TestStreamingTimer:
    def test_no_tokens_returns_none(self):
        t = StreamingTimer()
        stats = t.stats()
        assert stats["ttft_s"] is None
        assert stats["inter_token_s"] is None
        assert stats["end_to_end_s"] is None

    def test_single_token(self):
        t = StreamingTimer()
        t.mark_token()
        t.mark_done()
        stats = t.stats()
        assert stats["ttft_s"] >= 0
        assert stats["inter_token_s"] is None  # need ≥2 tokens
        assert stats["end_to_end_s"] >= 0

    def test_token_count(self):
        t = StreamingTimer()
        for _ in range(5):
            t.mark_token()
        t.mark_done()
        assert t.stats()["token_count"] == 5
