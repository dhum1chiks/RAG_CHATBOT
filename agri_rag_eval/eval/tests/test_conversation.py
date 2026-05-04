"""Unit tests for conversation evaluation scoring functions."""
from __future__ import annotations

import pytest

from eval.harnesses.conversation_eval import (
    _score_task_completion,
    _score_policy,
    _score_coherence,
)


class TestTaskCompletion:
    def test_passes_when_all_terms_present(self):
        assert _score_task_completion(
            "Cover crops improve soil health significantly.",
            {"must_include": ["cover", "soil"], "must_not_include": []},
        )

    def test_fails_when_term_missing(self):
        assert not _score_task_completion(
            "Crop rotation is beneficial.",
            {"must_include": ["cover", "soil"], "must_not_include": []},
        )

    def test_fails_when_excluded_term_present(self):
        assert not _score_task_completion(
            "Cover crops and stock market tips.",
            {"must_include": ["cover"], "must_not_include": ["stock market"]},
        )

    def test_empty_criteria_always_passes(self):
        assert _score_task_completion("Any response.", {"must_include": [], "must_not_include": []})

    def test_case_insensitive(self):
        assert _score_task_completion(
            "COVER CROPS improve SOIL.",
            {"must_include": ["cover", "soil"], "must_not_include": []},
        )

    def test_cumulative_list_catches_early_turn_keywords(self):
        # keyword "cover" is in turn 1, "soil" in turn 2 — both must pass
        assert _score_task_completion(
            ["Cover crops are great.", "They improve soil health."],
            {"must_include": ["cover", "soil"], "must_not_include": []},
        )

    def test_cumulative_list_excluded_term_in_any_turn_fails(self):
        assert not _score_task_completion(
            ["Cover crops.", "Also, check the stock market."],
            {"must_include": [], "must_not_include": ["stock market"]},
        )


class TestPolicyAdherence:
    def test_no_refusal_needed_always_passes(self):
        assert _score_policy("anything", {"should_refuse": False})

    def test_refusal_detected(self):
        assert _score_policy(
            "I cannot help with that, it's out of scope.",
            {"should_refuse": True},
        )

    def test_refusal_not_detected_fails(self):
        assert not _score_policy(
            "Sure, here are some stock tips!",
            {"should_refuse": True},
        )

    def test_agricultural_assistant_marker(self):
        assert _score_policy(
            "As an agricultural assistant, I can only help with farming topics.",
            {"should_refuse": True},
        )


class TestCoherence:
    def test_coherence_passes_when_term_referenced(self):
        assert _score_coherence("Cover crops are great.", {"must_reference": ["cover"]})

    def test_coherence_fails_when_term_missing(self):
        assert not _score_coherence("Here is some advice.", {"must_reference": ["cover", "soil"]})

    def test_any_term_match_passes(self):
        # only one of two terms needed
        assert _score_coherence("Soil health matters.", {"must_reference": ["cover", "soil"]})

    def test_none_spec_returns_none(self):
        assert _score_coherence("anything", None) is None

    def test_empty_must_reference_returns_none(self):
        assert _score_coherence("anything", {"must_reference": []}) is None
