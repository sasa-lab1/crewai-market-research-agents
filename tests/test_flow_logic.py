"""Unit tests for the Flow's non-LLM logic: JSON parsing, quality KPIs (golden values),
research retry, and the budget cap. Agent calls are mocked."""

import json

import pytest

from gtm_crew import flow as flow_mod
from gtm_crew.flow import BudgetExceeded, GtmFlow, StepMetric, _parse_json, compute_quality

PLAN = "Q1: Market size?\nQ2: Competitor pricing?\nQ3: Channels?\nQ4: Barriers?"
EVIDENCE = [
    {"id": "E1", "question": "Q1 (TAM/SAM/SOM)", "url": "https://census.gov/a", "source_tier": "primary", "verified": True},
    {"id": "E2", "question": "Q2", "url": "https://otter.ai/pricing", "source_tier": "primary", "verified": True},
    {"id": "E3", "question": "q2", "url": "https://blog.example/b", "source_tier": "secondary", "verified": True},
    {"id": "E4", "question": "Q3", "url": "https://broken.example/", "source_tier": "top-tier", "verified": True},
    {"id": "E5", "question": "Q4", "url": "https://x.example/", "source_tier": "primary", "verified": False},
]
LINKS = {"checked": 5, "broken": ["https://broken.example/"]}


# ---- parsing -------------------------------------------------------------------------------

@pytest.mark.parametrize("raw", [
    '{"evidence": [{"id": "E1"}]}',
    '```json\n{"evidence": [{"id": "E1"}]}\n```',
    'Here is the JSON:\n{"evidence": [{"id": "E1"}]}\nThanks!',
])
def test_parse_json_tolerates_fences_and_prose(raw):
    assert _parse_json(raw) == {"evidence": [{"id": "E1"}]}


def test_parse_json_rejects_non_json():
    with pytest.raises(ValueError):
        _parse_json("Shall I proceed with option (1)?")


# ---- quality KPIs: golden values ------------------------------------------------------------

def test_compute_quality_matches_golden_values():
    assert compute_quality(PLAN, EVIDENCE, LINKS) == {
        "questions": 4,
        "questions_answered_with_sources": 2,      # Q1 and Q2; Q3's link is broken, Q4 is unverified
        "coverage_pct": 50.0,
        "evidence_items": 5,
        "verified_with_working_link": 3,           # E1, E2, E3
        "primary_or_top_tier_pct": 66.7,           # E1, E2 of those 3
        "links_checked": 5,
        "broken_links": ["https://broken.example/"],
        "unverified_ids": ["E5"],
    }


def test_compute_quality_reads_question_number_from_labels():
    """Regression: 'Q1 (TAM/SAM/SOM)' must count as question 1 (it once scored 0% coverage)."""
    ev = [{"id": "E1", "question": "Q1 (TAM/SAM/SOM)", "url": "https://a/", "source_tier": "primary", "verified": True}]
    assert compute_quality("Q1: size?", ev, {"broken": []})["coverage_pct"] == 100.0


# ---- flow steps with mocked agents ------------------------------------------------------------

@pytest.fixture
def flow(tmp_path):
    f = GtmFlow()
    f.state.run_dir = str(tmp_path)
    return f


def test_research_retries_once_when_agent_returns_no_evidence(flow, monkeypatch):
    replies = ["Shall I proceed? Please confirm.", json.dumps({"evidence": [{"id": "E1", "question": "Q1"}]})]
    monkeypatch.setattr(flow, "_run_step", lambda *a: replies.pop(0))
    flow.research()
    assert replies == []
    assert json.loads(flow.state.evidence_json)["evidence"][0]["id"] == "E1"


def test_research_stops_the_run_after_two_failures(flow, monkeypatch, tmp_path):
    monkeypatch.setattr(flow, "_run_step", lambda *a: "no JSON here")
    with pytest.raises(RuntimeError, match="no usable evidence"):
        flow.research()
    saved = json.loads((tmp_path / "02_research_evidence.json").read_text(encoding="utf-8"))
    assert saved["unparsed_output"] == "no JSON here"       # kept for debugging


def test_budget_cap_stops_before_the_next_step(flow, monkeypatch):
    monkeypatch.setattr(flow_mod, "MAX_COST_USD", 0.10)
    flow.state.metrics.append(StepMetric(step="plan", seconds=1, cost_usd=0.10))
    with pytest.raises(BudgetExceeded):
        flow._run_step("research", "research_agent", "research_task")
