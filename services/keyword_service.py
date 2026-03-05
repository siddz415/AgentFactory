"""
Keyword Generation Service.

POST /generate-keywords
  Input : {"text": "startup marketing platform"}
  Output: {"keywords": ["startup marketing", "growth tools", ...]}
"""
import logging
import re
from typing import List

from integrations.llm_provider import complete

logger = logging.getLogger(__name__)


def generate_keywords(text: str) -> List[str]:
    """
    Extract/generate marketing keywords for *text*.

    Uses an LLM when available; falls back to a simple frequency-based extractor.
    """
    prompt = (
        f"Generate 5 concise marketing keywords or phrases for the following topic. "
        f"Return only a comma-separated list, no explanations.\n\nTopic: {text}"
    )
    raw = complete(prompt)

    # Parse comma-separated output into a clean list
    keywords = [kw.strip().strip('"').strip("'") for kw in raw.split(",") if kw.strip()]

    if not keywords:
        # Fallback: naive word extraction
        words = re.findall(r"\b[a-zA-Z]{4,}\b", text)
        keywords = list(dict.fromkeys(words))[:5]

    logger.info("Generated %d keywords for text '%s...'", len(keywords), text[:40])
    return keywords[:10]  # cap at 10 keywords
