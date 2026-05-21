"""Tests for LLM client helpers."""

import pytest

from mimo_review.llm import LLMClient


def test_parse_json_plain():
    out = LLMClient.parse_json('{"a": 1, "b": "x"}')
    assert out == {"a": 1, "b": "x"}


def test_parse_json_fenced():
    raw = '```json\n{"x": 42}\n```'
    assert LLMClient.parse_json(raw) == {"x": 42}


def test_parse_json_with_prose():
    raw = "Here you go:\n{\"y\": [1, 2]}\n— that is the answer."
    out = LLMClient.parse_json(raw)
    assert out == {"y": [1, 2]}


def test_parse_json_invalid_raises():
    with pytest.raises(Exception):
        LLMClient.parse_json("not json at all")
