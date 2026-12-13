"""CrewAI Flow: brief -> plan -> research -> quality check -> analysis -> strategy -> document -> Google Doc + PDF.

Each step hands its output to the next through the flow state. Interim outputs,
a run log and metrics (latency, tokens, cost per step) are saved to output/<run_id>/.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from datetime import date, datetime
from pathlib import Path

import httpx
from crewai.flow.flow import Flow, listen, start
from pydantic import BaseModel, Field
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

from gtm_crew import gdocs
from gtm_crew.crew import MCP_URL, GtmCrew
from gtm_crew.research_core import _redact, check_links, reset_search_budget

log = logging.getLogger("gtm.flow")

# USD per 1M tokens. Defaults are gpt-5-mini list prices; check your Azure pricing.
PRICE_IN = float(os.getenv("PRICE_INPUT_PER_1M", "0.25"))
PRICE_OUT = float(os.getenv("PRICE_OUTPUT_PER_1M", "2.00"))
MAX_COST_USD = float(os.getenv("MAX_COST_USD", "1.00"))


class BudgetExceeded(RuntimeError):
    pass


class ContentFiltered(RuntimeError):
    pass


def _is_content_filter(exc: BaseException) -> bool:
    """An Azure content-filter block (Prompt Shields false positives are triggered by fetched web
    page text). Retried once like any other failure: agents take a different path through the web
    on each attempt, so a retry often passes."""
    return "content_filter" in str(exc) or "ResponsibleAIPolicyViolation" in str(exc)


class StepMetric(BaseModel):
    step: str
    seconds: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    attempts: int = 1


class GtmState(BaseModel):
    # inputs
    product: str = ""
    market: str = ""
    brief: str = ""
    # interim outputs
    run_dir: str = ""
    research_plan: str = ""
    evidence_json: str = ""
    quality: dict = Field(default_factory=dict)
    analysis: str = ""
    gtm_plan: str = ""
    document: str = ""
    google_doc: dict = Field(default_factory=dict)
    # observability
    metrics: list[StepMetric] = Field(default_factory=list)
    started_at: float = 0.0


def _parse_json(text: str) -> dict:
    """Parse JSON from an LLM reply, tolerating code fences or stray prose."""
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    start_i, end_i = text.find("{"), text.rfind("}")
    return json.loads(text[start_i:end_i + 1])


def compute_quality(research_plan: str, evidence: list[dict], links: dict) -> dict:
    """KPIs from the plan, the evidence items and a check_links result. No LLM."""
    questions = set(re.findall(r"\bQ(\d+)\b", research_plan))
    broken = set(links.get("broken", []))
    good = [e for e in evidence if e.get("verified") is True and e.get("url") and e["url"] not in broken]

    def qnum(e):  # "Q3", "q3", "3" and "Q3 (pricing)" all mean question 3
        m = re.search(r"\d+", str(e.get("question", "")))
        return m.group(0) if m else None

    answered = {qnum(e) for e in good} & questions
    top_tier = [e for e in good if e.get("source_tier") in ("primary", "top-tier")]
    return {
        "questions": len(questions),
        "questions_answered_with_sources": len(answered),
        "coverage_pct": round(100 * len(answered) / max(len(questions), 1), 1),
        "evidence_items": len(evidence),
        "verified_with_working_link": len(good),
        "primary_or_top_tier_pct": round(100 * len(top_tier) / max(len(good), 1), 1),
        "links_checked": links.get("checked", 0),
        "broken_links": sorted(broken),
        "unverified_ids": [e.get("id") for e in evidence if e.get("verified") is not True],
    }


class GtmFlow(Flow[GtmState]):

    # ---- helpers -----------------------------------------------------------

    def _inputs(self) -> dict:
        s = self.state
        return {
            "product": s.product, "market": s.market, "brief": s.brief,
            "today": date.today().isoformat(),
            "research_plan": s.research_plan, "evidence_json": s.evidence_json,
            "analysis": s.analysis, "gtm_plan": s.gtm_plan,
            "quality_report": json.dumps(s.quality, indent=1),
        }

    def _save(self, name: str, content: str) -> None:
        Path(self.state.run_dir, name).write_text(content, encoding="utf-8")

    def _total_cost(self) -> float:
        return sum(m.cost_usd for m in self.state.metrics)

    def _run_step(self, step: str, agent_name: str, task_name: str) -> str:
        """Run one agent task with retries, and record its latency, tokens and cost."""
        if self._total_cost() >= MAX_COST_USD:
            raise BudgetExceeded(f"Budget cap ${MAX_COST_USD:.2f} reached before step '{step}'")

        attempts = 0

        @retry(stop=stop_after_attempt(2), wait=wait_exponential(min=5, max=30), reraise=True,
               before_sleep=lambda rs: log.error("step %s: attempt %d failed: %s: %s", step, rs.attempt_number,
                                                 type(rs.outcome.exception()).__name__,
                                                 _redact(str(rs.outcome.exception()))[:500]))
        def _kickoff():
            nonlocal attempts
            attempts += 1
            if attempts > 1:
                log.warning("step %s: retry attempt %d", step, attempts)
            return self.gtm.step(agent_name, task_name).kickoff(inputs=self._inputs())

        log.info("step %s: started (%s)", step, agent_name)
        t0 = time.perf_counter()
        try:
            result = _kickoff()
        except Exception as e:
            if _is_content_filter(e):
                raise ContentFiltered(
                    f"Step '{step}' was blocked by the Azure content filter on your Foundry deployment. "
                    "If the blocked category is 'jailbreak' or 'indirect_attack', it is likely a false "
                    "positive: in Foundry, attach a content filter to the deployment that sets Prompt "
                    "Shields to annotate-only. Details: " + str(e)[:300]) from e
            raise
        seconds = time.perf_counter() - t0

        # The agents share one LLM object whose usage counter is cumulative across steps,
        # so this step's usage is the difference from the running total before it.
        u = result.token_usage
        cum_p, cum_c = (u.prompt_tokens, u.completion_tokens) if u else (0, 0)
        p = cum_p - sum(m.prompt_tokens for m in self.state.metrics)
        c = cum_c - sum(m.completion_tokens for m in self.state.metrics)
        cost = p / 1e6 * PRICE_IN + c / 1e6 * PRICE_OUT
        self.state.metrics.append(StepMetric(step=step, seconds=round(seconds, 1), prompt_tokens=p,
                                             completion_tokens=c, cost_usd=round(cost, 4), attempts=attempts))
        log.info("step %s: done in %.1fs, %d+%d tokens, $%.4f (run total $%.4f)",
                 step, seconds, p, c, cost, self._total_cost())
        return result.raw

    # ---- flow steps ----------------------------------------------------------

    @start()
    def preflight(self):
        run_id = datetime.now().strftime("%Y%m%d-%H%M%S")
        run_dir = Path("output") / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        self.state.run_dir = str(run_dir)
        self.state.started_at = time.time()

        handler = logging.FileHandler(run_dir / "run.log", encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        logging.getLogger("gtm").addHandler(handler)
        logging.getLogger("gtm").setLevel(logging.INFO)

        log.info("run %s: product=%r market=%r", run_id, self.state.product, self.state.market)
        reset_search_budget()
        try:
            httpx.post(MCP_URL, json={"jsonrpc": "2.0", "id": 0, "method": "tools/list"},
                       headers={"Accept": "application/json, text/event-stream"}, timeout=5).raise_for_status()
        except httpx.HTTPError as e:
            raise RuntimeError(f"MCP server not reachable at {MCP_URL}. Start it with "
                               f"'python -m gtm_crew.mcp_server'. ({e})") from e
        if not os.getenv("SERPAPI_API_KEY"):
            log.warning("SERPAPI_API_KEY is not set: web search will return no results")
        self.gtm = GtmCrew()

    @listen(preflight)
    def plan(self):
        self.state.research_plan = self._run_step("plan", "head_planner", "planning_task")
        self._save("01_research_plan.md", self.state.research_plan)

    @listen(plan)
    def research(self):
        # One retry if the agent doesn't return usable evidence (e.g. it stops to ask a
        # question); then stop the run rather than build a strategy on no evidence.
        for attempt in (1, 2):
            raw = self._run_step("research", "research_agent", "research_task")
            try:
                evidence = _parse_json(raw)
            except (json.JSONDecodeError, ValueError):
                evidence = {"evidence": [], "unparsed_output": raw}
            self.state.evidence_json = json.dumps(evidence, ensure_ascii=False, indent=1)
            self._save("02_research_evidence.json", self.state.evidence_json)
            if evidence.get("evidence"):
                return
            log.error("research attempt %d returned no evidence items (output starts: %r)", attempt, raw[:200])
        raise RuntimeError("Research Agent returned no usable evidence twice; see "
                           f"{self.state.run_dir}/02_research_evidence.json")

    @listen(research)
    def quality_check(self):
        """No LLM: measure coverage and source quality, and check every cited link."""
        evidence = json.loads(self.state.evidence_json).get("evidence", [])
        links = check_links([e.get("url", "") for e in evidence])
        self.state.quality = compute_quality(self.state.research_plan, evidence, links)
        log.info("quality: %s", {k: v for k, v in self.state.quality.items() if not isinstance(v, list)})
        self._save("02b_quality_report.json", json.dumps(self.state.quality, indent=1))

    @listen(quality_check)
    def analyze(self):
        self.state.analysis = self._run_step("analyze", "analyst_agent", "analysis_task")
        self._save("03_analysis.md", self.state.analysis)

    @listen(analyze)
    def strategize(self):
        self.state.gtm_plan = self._run_step("strategize", "strategy_agent", "strategy_task")
        self._save("04_gtm_plan.md", self.state.gtm_plan)

    @listen(strategize)
    def document(self):
        self.state.document = self._run_step("document", "head_planner", "documentation_task")
        self._save("05_gtm_strategy_document.md", self.state.document)

    @listen(document)
    def export(self):
        """Google Doc + PDF copy + post-write validation. Optional: skipped until you sign in to Google."""
        if not gdocs.is_configured():
            log.info("google docs export skipped (not signed in: python -m gtm_crew.gdocs --auth)")
            self.state.google_doc = {"skipped": True}
            return
        t0 = time.perf_counter()
        try:
            self.state.google_doc = gdocs.export_run(self.state.run_dir)
        except Exception as e:  # the markdown document is already saved; don't fail the run
            log.error("google docs export failed: %s", e)
            self.state.google_doc = {"error": str(e)[:500]}
        self.state.google_doc["seconds"] = round(time.perf_counter() - t0, 1)

    @listen(export)
    def finalize(self):
        s = self.state
        summary = {
            "run_dir": s.run_dir,
            "inputs": {"product": s.product, "market": s.market, "brief": s.brief},
            "latency_min": round((time.time() - s.started_at) / 60, 2),
            "total_tokens": sum(m.prompt_tokens + m.completion_tokens for m in s.metrics),
            "total_cost_usd": round(self._total_cost(), 4),
            "budget_cap_usd": MAX_COST_USD,
            "quality": s.quality,
            "google_doc": s.google_doc,
            "steps": [m.model_dump() for m in s.metrics],
        }
        self._save("metrics.json", json.dumps(summary, indent=1))
        log.info("run complete: %.2f min, $%.4f, coverage %s%%",
                 summary["latency_min"], summary["total_cost_usd"], s.quality.get("coverage_pct"))
        return summary
