"""
Text Summarization Service.

POST /summarize
  Input : {"text": "<long text>"}
  Output: {"summary": "<concise summary>"}
"""
import logging

from integrations.llm_provider import complete

logger = logging.getLogger(__name__)

MAX_INPUT_CHARS = 8000  # guard against huge payloads


def summarize(text: str, max_sentences: int = 3) -> str:
    """
    Produce a concise summary of *text*.

    Parameters
    ----------
    text:
        The document to summarize.
    max_sentences:
        Approximate number of sentences the summary should contain.

    Returns
    -------
    str
        Summary text.
    """
    if not text or not text.strip():
        return ""

    # Truncate very long inputs to stay within token budgets
    truncated = text[:MAX_INPUT_CHARS]
    if len(text) > MAX_INPUT_CHARS:
        logger.warning("Input text truncated from %d to %d characters.", len(text), MAX_INPUT_CHARS)

    prompt = (
        f"Summarize the following text in {max_sentences} sentences or fewer. "
        f"Be concise and factual.\n\n{truncated}"
    )
    summary = complete(prompt).strip()
    logger.info("Summarized text (%d chars → %d chars).", len(text), len(summary))
    return summary
