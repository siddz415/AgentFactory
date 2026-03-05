"""
Data Cleaning Service.

POST /clean-data
  Input : {"data": <any JSON value>}
  Output: {"cleaned": <structured JSON>}

Cleaning operations
-------------------
- Remove null / None values from dicts
- Strip whitespace from string values
- Deduplicate list items
- Flatten single-element lists
- Normalize keys to snake_case
"""
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)


def _to_snake_case(key: str) -> str:
    """Convert a camelCase or PascalCase key to snake_case."""
    s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", key)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()


def clean_data(data: Any) -> Any:
    """
    Recursively clean *data* according to the service's rules.

    Parameters
    ----------
    data:
        Arbitrary JSON-compatible Python value.

    Returns
    -------
    Any
        Cleaned value.
    """
    if isinstance(data, dict):
        cleaned = {}
        for key, value in data.items():
            clean_key = _to_snake_case(str(key))
            clean_value = clean_data(value)
            # Drop None / empty-string values
            if clean_value is None or clean_value == "":
                continue
            cleaned[clean_key] = clean_value
        return cleaned

    if isinstance(data, list):
        # Clean each element and deduplicate
        seen = []
        for item in data:
            cleaned_item = clean_data(item)
            if cleaned_item not in seen:
                seen.append(cleaned_item)
        # Flatten single-element lists
        if len(seen) == 1:
            return seen[0]
        return seen

    if isinstance(data, str):
        return data.strip()

    return data
