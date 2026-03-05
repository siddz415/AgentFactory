"""
Market Analyst Agent.

Scans the service registry to identify demand gaps and profitable opportunities,
then dispatches build requests to the BuilderAgent.
"""
import logging
from typing import List

from economy.service_registry import service_registry
from integrations.llm_provider import complete

logger = logging.getLogger(__name__)

# Predefined catalogue of services the agent may decide to build
SERVICE_CATALOGUE = [
    {
        "name": "keyword_service",
        "endpoint": "/services/generate-keywords",
        "description": "Generate marketing keywords from a text prompt.",
        "demand_score": 8,
    },
    {
        "name": "summarizer_service",
        "endpoint": "/services/summarize",
        "description": "Summarize long text into a concise paragraph.",
        "demand_score": 9,
    },
    {
        "name": "data_cleaning_service",
        "endpoint": "/services/clean-data",
        "description": "Clean and normalize messy JSON data.",
        "demand_score": 7,
    },
]


class MarketAnalystAgent:
    """Identifies market demand and recommends services to build."""

    def __init__(self):
        self.name = "MarketAnalystAgent"

    def scan_market(self) -> List[dict]:
        """
        Analyse the current service registry and identify profitable opportunities.

        Returns a list of service specs that should be built/listed.
        """
        existing_names = {s.name for s in service_registry.list_all()}
        missing = [s for s in SERVICE_CATALOGUE if s["name"] not in existing_names]

        if not missing:
            logger.info("[%s] All catalogue services already exist.", self.name)
            return []

        # Ask LLM for a demand analysis (stub-safe)
        prompt = (
            "You are a market analyst for an AI micro-SaaS platform. "
            f"The following services are missing from the marketplace: "
            f"{[s['name'] for s in missing]}. "
            "Which one has the highest demand right now? Reply with just the service name."
        )
        recommendation = complete(prompt).strip().lower()
        logger.info("[%s] LLM demand recommendation: %s", self.name, recommendation)

        # Sort missing by demand score (desc)
        missing_sorted = sorted(missing, key=lambda s: s["demand_score"], reverse=True)

        logger.info(
            "[%s] Identified %d service(s) to build: %s",
            self.name, len(missing_sorted), [s["name"] for s in missing_sorted],
        )
        return missing_sorted

    def run(self) -> dict:
        """Run a single market analysis cycle."""
        opportunities = self.scan_market()
        return {
            "agent": self.name,
            "opportunities": opportunities,
            "count": len(opportunities),
        }
