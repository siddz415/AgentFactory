"""
LLM provider abstraction layer.

Wraps LangChain/OpenAI so the rest of the codebase remains provider-agnostic.
Falls back to deterministic stub responses when no API key is configured.
"""
import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)

OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")


def _is_stub_mode() -> bool:
    return not OPENAI_API_KEY


def get_llm(temperature: float = 0.7, model: str = "gpt-3.5-turbo"):
    """
    Return a LangChain-compatible LLM instance.

    Returns a stub LLM when OPENAI_API_KEY is not set.
    """
    if _is_stub_mode():
        return _StubLLM()

    try:
        from langchain_openai import ChatOpenAI  # noqa: PLC0415
        return ChatOpenAI(
            model=model,
            temperature=temperature,
            openai_api_key=OPENAI_API_KEY,
        )
    except ImportError:
        logger.warning("langchain_openai not installed; using stub LLM.")
        return _StubLLM()


def complete(prompt: str, temperature: float = 0.7, max_tokens: int = 512) -> str:
    """
    Simple one-shot completion helper.

    Uses a real LLM if OPENAI_API_KEY is set, otherwise returns a stub response.
    """
    if _is_stub_mode():
        return _stub_complete(prompt)

    try:
        from langchain_openai import ChatOpenAI  # noqa: PLC0415
        from langchain_core.messages import HumanMessage  # noqa: PLC0415

        llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=temperature,
            max_tokens=max_tokens,
            openai_api_key=OPENAI_API_KEY,
        )
        result = llm.invoke([HumanMessage(content=prompt)])
        return result.content.strip()
    except Exception as exc:
        logger.warning("LLM completion failed (%s); using stub response.", exc)
        return _stub_complete(prompt)


def _stub_complete(prompt: str) -> str:
    """Return a deterministic stub completion based on keywords in the prompt."""
    prompt_lower = prompt.lower()

    if "keyword" in prompt_lower:
        return "marketing automation, AI tools, SaaS platform, growth hacking, lead generation"

    if "summar" in prompt_lower:
        return (
            "This is an AI-generated summary. The text discusses key concepts "
            "related to the submitted content and highlights the main points."
        )

    if "clean" in prompt_lower or "json" in prompt_lower:
        return '{"status": "cleaned", "records": []}'

    if "demand" in prompt_lower or "market" in prompt_lower:
        return "High demand detected for text processing and data analysis services."

    if "profit" in prompt_lower or "roi" in prompt_lower:
        return "Service shows positive ROI; recommend scaling usage."

    return "Stub LLM response: request processed successfully."


class _StubLLM:
    """Minimal LangChain-compatible stub LLM for demo/offline use."""

    def invoke(self, messages: list) -> "_StubMessage":  # noqa: ANN001
        combined = " ".join(
            m.content if hasattr(m, "content") else str(m) for m in messages
        )
        return _StubMessage(_stub_complete(combined))

    def __call__(self, prompt: str) -> str:
        return _stub_complete(prompt)


class _StubMessage:
    def __init__(self, content: str):
        self.content = content
