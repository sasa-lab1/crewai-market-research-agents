"""The four agents and their tasks. The Flow in flow.py runs them step by step.

GtmCrew().crew() is the entry point for `crewai chat`: a crew that asks only for
product, market and brief, and whose kickoff runs the whole Flow.
"""

import json
import os
import re
from pathlib import Path
from typing import Any

from crewai import Agent, Crew, Process, Task
from crewai.mcp import MCPServerHTTP, create_static_tool_filter
from crewai.project import CrewBase, agent, task

from gtm_crew.llm import foundry_chat_llm, foundry_llm
from gtm_crew.tools import SerpApiSearchTool

MCP_URL = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8000/mcp")


def research_mcp(*tool_names: str) -> MCPServerHTTP:
    """The MCP research server, limited to the named tools."""
    return MCPServerHTTP(
        url=MCP_URL,
        streamable=True,
        tool_filter=create_static_tool_filter(allowed_tool_names=list(tool_names)),
    )


def _section(markdown: str, heading: str) -> str:
    """The body of the first '## <heading>' section, or '' if there is none."""
    m = re.search(rf"^##\s+{heading}.*?$(.*?)(?=^##\s|\Z)", markdown, re.IGNORECASE | re.MULTILINE | re.DOTALL)
    return m.group(1).strip() if m else ""


class GtmChatCrew(Crew):
    """What `crewai chat` runs: kickoff starts the full GTM Flow and returns a chat-sized summary."""

    def kickoff(self, inputs: dict[str, Any] | None = None, **_: Any) -> str:  # type: ignore[override]
        from gtm_crew.flow import GtmFlow  # here, not at the top: flow.py imports this module

        inputs = inputs or {}
        brief = {k: str(inputs.get(k, "")).strip() for k in ("product", "market", "brief")}
        summary = GtmFlow().kickoff(inputs=brief)

        run_dir = Path(summary["run_dir"])
        doc = (run_dir / "05_gtm_strategy_document.md").read_text(encoding="utf-8")
        q = summary["quality"]
        g = summary.get("google_doc", {})
        return "\n\n".join(filter(None, [
            f"GTM strategy ready: {(run_dir / '05_gtm_strategy_document.md').resolve()}",
            g.get("url") and f"Google Doc: {g['url']}\nPDF: {Path(g['pdf_path']).resolve()}",
            f"Run metrics: {summary['latency_min']} min | {summary['total_tokens']} tokens | "
            f"${summary['total_cost_usd']} (cap ${summary['budget_cap_usd']}) | "
            f"coverage {q.get('coverage_pct')}% | primary/top-tier sources {q.get('primary_or_top_tier_pct')}% | "
            f"broken links {len(q.get('broken_links', []))}",
            "EXECUTIVE SUMMARY\n" + (_section(doc, "Executive summary") or doc[:3000]),
            "Interim outputs (plan, evidence JSON, analysis, GTM plan, metrics) are in "
            f"{run_dir.resolve()}",
            "Full metrics: " + json.dumps([{k: s[k] for k in ("step", "seconds", "cost_usd")}
                                           for s in summary["steps"]]),
        ]))


@CrewBase
class GtmCrew:
    """Head Planner, Research Agent, Analyst Agent and Strategy Agent."""

    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    def __init__(self) -> None:
        self.llm = foundry_llm()

    def _agent(self, name: str, **kwargs) -> Agent:
        return Agent(
            config=self.agents_config[name],
            llm=self.llm,
            verbose=True,
            max_iter=int(os.getenv("AGENT_MAX_ITER", "15")),  # caps tool loops, and so cost
            max_retry_limit=2,
            **kwargs,
        )

    # ---- Agents and their tools --------------------------------------------

    @agent
    def head_planner(self) -> Agent:
        # Validates the final references list.
        return self._agent("head_planner", mcps=[research_mcp("check_links")])

    @agent
    def research_agent(self) -> Agent:
        # Finds sources (SerpAPI), reads them and checks they resolve (MCP).
        return self._agent(
            "research_agent",
            tools=[SerpApiSearchTool()],
            mcps=[research_mcp("fetch_page", "check_links")],
        )

    @agent
    def analyst_agent(self) -> Agent:
        # Re-reads cited pages (e.g. pricing pages) to confirm details.
        return self._agent("analyst_agent", mcps=[research_mcp("fetch_page")])

    @agent
    def strategy_agent(self) -> Agent:
        # Looks up channel and launch benchmarks.
        return self._agent("strategy_agent", tools=[SerpApiSearchTool()])

    # ---- Tasks -------------------------------------------------------------

    @task
    def planning_task(self) -> Task:
        return Task(config=self.tasks_config["planning_task"])

    @task
    def research_task(self) -> Task:
        return Task(config=self.tasks_config["research_task"])

    @task
    def analysis_task(self) -> Task:
        return Task(config=self.tasks_config["analysis_task"])

    @task
    def strategy_task(self) -> Task:
        return Task(config=self.tasks_config["strategy_task"])

    @task
    def documentation_task(self) -> Task:
        return Task(config=self.tasks_config["documentation_task"])

    # ---- Entry point for `crewai chat` --------------------------------------

    def crew(self) -> Crew:
        """The crew `crewai chat` loads. Its one task uses only {product}, {market} and
        {brief}, so those are the only inputs the chat asks for; kickoff runs the Flow."""
        planner = Agent(config=self.agents_config["head_planner"], llm=self.llm)  # no tools: never runs
        pipeline = Task(
            description=(
                "Run the full multi-agent GTM pipeline for {product} in the {market} market. "
                "Brief: {brief}. The Head Planner writes a research plan, the Research Agent "
                "collects cited evidence (SerpAPI and MCP tools), the Analyst Agent builds "
                "competitor tables, a pricing matrix, SWOT and 7P, the Strategy Agent drafts "
                "the GTM plan, and the Head Planner compiles the final strategy document."
            ),
            expected_output="A cited go-to-market strategy document for {product}.",
            agent=planner,
        )
        return GtmChatCrew(agents=[planner], tasks=[pipeline], chat_llm=foundry_chat_llm())

    # ---- One-step crews, used by the Flow ----------------------------------

    def step(self, agent_name: str, task_name: str) -> Crew:
        """A crew that runs a single task with its agent."""
        return Crew(
            agents=[getattr(self, agent_name)()],
            tasks=[getattr(self, task_name)()],
            process=Process.sequential,
            verbose=True,
        )
