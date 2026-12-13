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


class _ToolLookup(dict):
    """Function registry that also finds a function by its sanitized name.

    `crewai chat` registers the crew's function as 'GtmCrew', but CrewAI sends the tool
    to the model as 'gtm_crew' (lowercase, snake_case), so the model's call to 'gtm_crew'
    was not found and the chat silently did nothing.
    """

    def _resolve(self, name):
        from crewai.utilities.string_utils import sanitize_tool_name
        if dict.__contains__(self, name):
            return name
        return next((k for k in self if sanitize_tool_name(k) == name), None)

    def __contains__(self, name) -> bool:
        return self._resolve(name) is not None

    def __getitem__(self, name):
        key = self._resolve(name)
        if key is None:
            raise KeyError(name)
        return dict.__getitem__(self, key)


def foundry_chat_llm() -> LLM:
    """The Foundry LLM for `crewai chat`: same model, with tool-name lookup that works."""
    llm = foundry_llm()
    base = type(llm)

    class FoundryChatLLM(base):
        def call(self, messages, tools=None, callbacks=None, available_functions=None, **kwargs):
            if available_functions is not None:
                available_functions = _ToolLookup(available_functions)
            return super().call(messages, tools=tools, callbacks=callbacks,
                                available_functions=available_functions, **kwargs)

    FoundryChatLLM.__name__ = f"FoundryChat{base.__name__}"
    object.__setattr__(llm, "__class__", FoundryChatLLM)  # keep the configured instance, add the fix
    return llm
