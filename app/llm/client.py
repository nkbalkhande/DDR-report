"""LLM client abstraction built on LangChain.

A small :class:`LLMClient` protocol lets the rest of the system depend on an
interface rather than a concrete provider. A single :class:`LangChainLLMClient`
implementation talks to either provider via LangChain chat models, switchable
through ``settings.llm_provider``:

* ``openai``    -> ``langchain_openai.ChatOpenAI``
* ``anthropic`` -> ``langchain_anthropic.ChatAnthropic`` (Claude)

Both providers are requested in JSON-output mode and constrained by the strict
prompt + downstream schema validation.
"""
from __future__ import annotations

from typing import Protocol

from app.config import settings
from app.core.exceptions import LLMError
from app.services.logger import get_logger

log = get_logger("llm_client")

SUPPORTED_PROVIDERS = ("openai", "anthropic")


class LLMClient(Protocol):
    """Interface every provider implementation must satisfy."""

    async def acomplete_json(self, system_prompt: str, user_prompt: str) -> str:
        """Return the model's raw text response (expected to be JSON)."""
        ...


class LangChainLLMClient:
    """LangChain-backed chat client supporting OpenAI and Anthropic (Claude).

    The concrete chat model is selected at construction time from
    ``settings.llm_provider`` and invoked through the common LangChain
    ``BaseChatModel`` interface, so switching providers requires no code changes.
    """

    def __init__(self, provider: str | None = None) -> None:
        self.provider = (provider or settings.llm_provider).lower()
        if self.provider not in SUPPORTED_PROVIDERS:
            raise LLMError(
                f"Unsupported LLM provider {self.provider!r}. "
                f"Supported: {', '.join(SUPPORTED_PROVIDERS)}."
            )
        self.model_name = settings.resolved_model()
        self._chat = self._build_chat_model()

    # ------------------------------------------------------------------ #
    # Construction
    # ------------------------------------------------------------------ #
    def _build_chat_model(self):
        api_key = settings.resolved_api_key()
        if not api_key:
            raise LLMError(
                f"No API key configured for provider {self.provider!r}. "
                "Set OPENAI_API_KEY / ANTHROPIC_API_KEY (or LLM_API_KEY)."
            )

        if self.provider == "openai":
            return self._build_openai(api_key)
        return self._build_anthropic(api_key)

    def _build_openai(self, api_key: str):
        try:
            from langchain_openai import ChatOpenAI
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise LLMError(
                f"langchain-openai is not installed: {exc}. "
                "Install it to use the OpenAI provider."
            ) from exc

        kwargs: dict = dict(
            model=self.model_name,
            api_key=api_key,
            base_url=settings.llm_base_url or None,
            temperature=settings.llm_temperature,
            timeout=settings.llm_timeout_seconds,
            max_retries=0,  # retries handled by app.llm.retry
            model_kwargs={"response_format": {"type": "json_object"}},
        )
        # Reasoning models (gpt-5.x) accept a reasoning_effort knob that
        # dominates latency; "low"/"minimal" is far faster for this structured,
        # schema-constrained task. Only sent when explicitly configured.
        effort = (settings.llm_reasoning_effort or "").strip().lower()
        if effort:
            kwargs["reasoning_effort"] = effort
        return ChatOpenAI(**kwargs)

    def _build_anthropic(self, api_key: str):
        try:
            from langchain_anthropic import ChatAnthropic
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise LLMError(
                f"langchain-anthropic is not installed: {exc}. "
                "Install it to use the Anthropic (Claude) provider."
            ) from exc

        return ChatAnthropic(
            model=self.model_name,
            api_key=api_key,
            temperature=settings.llm_temperature,
            timeout=settings.llm_timeout_seconds,
            max_retries=0,  # retries handled by app.llm.retry
            max_tokens=4096,
        )

    # ------------------------------------------------------------------ #
    # Inference
    # ------------------------------------------------------------------ #
    async def acomplete_json(self, system_prompt: str, user_prompt: str) -> str:
        """Invoke the chat model asynchronously, freeing the event loop while the
        provider request is in flight (the dominant source of latency)."""
        messages = self._build_messages(system_prompt, user_prompt)
        try:
            response = await self._chat.ainvoke(messages)
        except Exception as exc:  # noqa: BLE001 - provider raises broadly
            raise LLMError(f"LLM request failed ({self.provider}): {exc}") from exc
        return self._content_or_raise(response)

    def _build_messages(self, system_prompt: str, user_prompt: str) -> list:
        from langchain_core.messages import HumanMessage, SystemMessage

        # Anthropic has no JSON response-format flag; steer it via the prompt.
        if self.provider == "anthropic":
            user_prompt = (
                f"{user_prompt}\n\n"
                "Respond with ONLY a single valid JSON object. Do not include "
                "markdown code fences or any commentary."
            )
        return [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]

    def _content_or_raise(self, response) -> str:
        content = self._extract_text(response)
        if not content.strip():
            raise LLMError("LLM returned an empty response.")
        return content

    @staticmethod
    def _extract_text(response) -> str:
        """Normalise a LangChain message's content to a plain string.

        Anthropic may return a list of content blocks; OpenAI returns a string.
        """
        content = getattr(response, "content", response)
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: list[str] = []
            for block in content:
                if isinstance(block, str):
                    parts.append(block)
                elif isinstance(block, dict) and "text" in block:
                    parts.append(str(block["text"]))
            return "".join(parts)
        return str(content)


def get_llm_client() -> LLMClient:
    """Return the configured LangChain LLM client.

    Raises :class:`LLMError` if the provider is unsupported or its API key is
    missing — there is no offline fallback.
    """
    provider = settings.llm_provider.lower()
    if provider not in SUPPORTED_PROVIDERS:
        raise LLMError(
            f"Unknown LLM provider {provider!r}. Supported: {', '.join(SUPPORTED_PROVIDERS)}."
        )
    log.info(f"Using LangChain LLM provider={provider} model={settings.resolved_model()}")
    return LangChainLLMClient(provider=provider)
