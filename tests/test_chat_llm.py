"""Unit tests for the `crewai chat` tool-name fix (no LLM calls)."""

import pytest

from gtm_crew.llm import _ToolLookup


def test_finds_function_by_registered_name():
    funcs = _ToolLookup({"GtmCrew": len})
    assert "GtmCrew" in funcs and funcs["GtmCrew"] is len


def test_finds_function_by_the_sanitized_name_the_model_uses():
    """CrewAI sends 'GtmCrew' to the model as 'gtm_crew'; the model's call must still resolve."""
    funcs = _ToolLookup({"GtmCrew": len})
    assert "gtm_crew" in funcs and funcs["gtm_crew"] is len


def test_unknown_function_is_still_not_found():
    funcs = _ToolLookup({"GtmCrew": len})
    assert "other_tool" not in funcs
    with pytest.raises(KeyError):
        funcs["other_tool"]
