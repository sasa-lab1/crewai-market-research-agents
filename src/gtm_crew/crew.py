"""The four agents and their tasks. The Flow in flow.py runs them step by step."""

import os

from crewai import Agent, Crew, Process, Task
from crewai.mcp import MCPServerHTTP, create_static_tool_filter
from crewai.project import CrewBase, agent, task

from gtm_crew.llm import foundry_llm
from gtm_crew.tools import SerpApiSearchTool

MCP_URL = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8000/mcp")


def research_mcp(*tool_names: str) -> MCPServerHTTP:
    """The MCP research server, limited to the named tools."""
    return MCPServerHTTP(
        url=MCP_URL,
        streamable=True,
        tool_filter=create_static_tool_filter(allowed_tool_names=list(tool_names)),
    )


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

    # ---- One-step crews, used by the Flow ----------------------------------

    def step(self, agent_name: str, task_name: str) -> Crew:
        """A crew that runs a single task with its agent."""
        return Crew(
            agents=[getattr(self, agent_name)()],
            tasks=[getattr(self, task_name)()],
            process=Process.sequential,
            verbose=True,
        )
