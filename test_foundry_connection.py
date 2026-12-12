"""Confirm that CrewAI can reach an LLM deployed in Microsoft Foundry.

Reads settings from .env (AZURE_ENDPOINT, AZURE_API_KEY, AZURE_API_VERSION,
AZURE_DEPLOYMENT_NAME), then runs three checks:
  1. Direct call with the OpenAI SDK (AzureOpenAI client)
  2. A single call through CrewAI's LLM class
  3. A one-agent, one-task Crew
"""

import os
import sys

from dotenv import load_dotenv

load_dotenv()

REQUIRED = ["AZURE_ENDPOINT", "AZURE_API_KEY", "AZURE_API_VERSION", "AZURE_DEPLOYMENT_NAME"]


def check_env() -> None:
    missing = [k for k in REQUIRED if not os.getenv(k) or "<" in os.getenv(k, "")]
    if missing:
        sys.exit(f"[FAIL] Missing or placeholder values in .env: {', '.join(missing)}")
    print(f"[ OK ] Endpoint:   {os.environ['AZURE_ENDPOINT']}")
    print(f"[ OK ] Deployment: {os.environ['AZURE_DEPLOYMENT_NAME']}")


def check_direct_sdk() -> None:
    from openai import AzureOpenAI

    client = AzureOpenAI(
        azure_endpoint=os.environ["AZURE_ENDPOINT"],
        api_key=os.environ["AZURE_API_KEY"],
        api_version=os.environ["AZURE_API_VERSION"],
    )
    resp = client.chat.completions.create(
        model=os.environ["AZURE_DEPLOYMENT_NAME"],
        messages=[{"role": "user", "content": "Reply with exactly: Foundry connection OK"}],
        max_completion_tokens=500,  # gpt-5 models reject max_tokens; reasoning uses tokens too
    )
    print(f"[ OK ] Direct SDK reply: {resp.choices[0].message.content!r} (model: {resp.model})")


def check_crewai_llm():
    from crewai import LLM

    llm = LLM(
        model=f"azure/{os.environ['AZURE_DEPLOYMENT_NAME']}",
        endpoint=os.environ["AZURE_ENDPOINT"],
        api_key=os.environ["AZURE_API_KEY"],
        api_version=os.environ["AZURE_API_VERSION"],
        # gpt-5 models reject 'stop'. CrewAI detects that from the deployment
        # name, which doesn't work when the name doesn't say gpt-5, so drop it explicitly.
        drop_params=True,
        additional_drop_params=["stop"],
    )
    reply = llm.call("Reply with exactly: CrewAI LLM OK")
    print(f"[ OK ] CrewAI LLM reply: {reply!r}")
    return llm


def check_crew(llm) -> None:
    from crewai import Agent, Crew, Task

    agent = Agent(
        role="Connection tester",
        goal="Confirm the LLM responds",
        backstory="You verify that infrastructure works.",
        llm=llm,
        verbose=False,
    )
    task = Task(
        description="Say 'Crew run OK' and nothing else.",
        expected_output="The text 'Crew run OK'",
        agent=agent,
    )
    result = Crew(agents=[agent], tasks=[task], verbose=False).kickoff()
    print(f"[ OK ] Crew result: {str(result)!r}")


def main() -> None:
    check_env()
    steps = [("Direct SDK", check_direct_sdk), ("CrewAI LLM", check_crewai_llm)]
    llm = None
    for name, fn in steps:
        try:
            out = fn()
            if out is not None:
                llm = out
        except Exception as e:  # noqa: BLE001
            sys.exit(f"[FAIL] {name}: {type(e).__name__}: {e}")
    try:
        check_crew(llm)
    except Exception as e:  # noqa: BLE001
        sys.exit(f"[FAIL] Crew: {type(e).__name__}: {e}")
    print("\nAll checks passed: CrewAI is connected to your Foundry model.")


if __name__ == "__main__":
    main()
