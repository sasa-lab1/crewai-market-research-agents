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
    )
