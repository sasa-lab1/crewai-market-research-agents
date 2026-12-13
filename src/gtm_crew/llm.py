"""Shared LLM for all agents: a Microsoft Foundry (Azure OpenAI) deployment configured in .env."""

import os

from crewai import LLM
from dotenv import load_dotenv

load_dotenv()


def foundry_llm() -> LLM:
    return LLM(
        model=f"azure/{os.environ['AZURE_DEPLOYMENT_NAME']}",
        endpoint=os.environ["AZURE_ENDPOINT"],
        api_key=os.environ["AZURE_API_KEY"],
        api_version=os.environ["AZURE_API_VERSION"],
        # The deployment runs gpt-5-mini, which rejects 'stop'. CrewAI detects that
        # from the deployment name, which doesn't say gpt-5, so drop it explicitly.
        drop_params=True,
        additional_drop_params=["stop"],
        # CrewAI also guesses the context window from the deployment name; for an unknown
        # name it assumes ~7k tokens and keeps summarising (and losing) the task context
        # during long tool loops. gpt-5-mini accepts 272k input tokens.
        context_window_size=int(os.getenv("LLM_CONTEXT_WINDOW", "272000")),
    )
