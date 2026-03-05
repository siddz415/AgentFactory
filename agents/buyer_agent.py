"""
Buyer Agent.

Discovers available services, compares price vs performance,
calls service endpoints, and pays using Nevermined.
"""
import logging
import random
from typing import List, Optional

from economy.service_registry import service_registry
from integrations.nevermined_client import process_payment
from database.db import db
from models.transaction_model import TransactionModel
from services.keyword_service import generate_keywords
from services.summarizer_service import summarize
from services.data_cleaning_service import clean_data

logger = logging.getLogger(__name__)

# Sample inputs used when the agent calls services autonomously
_SAMPLE_KEYWORD_INPUT = "AI-powered micro SaaS automation platform"
_SAMPLE_SUMMARIZE_INPUT = (
    "AgentFactory is an autonomous AI economy where specialized agents create, "
    "sell, and buy microservices. The system uses LangChain agents, FastAPI, "
    "and Nevermined for metered payments. Agents dynamically adjust pricing "
    "based on demand and shut down unprofitable services automatically."
)
_SAMPLE_CLEAN_INPUT = {
    "FirstName": "  Alice  ",
    "LastName": None,
    "emailAddress": "alice@example.com",
    "Tags": ["AI", "SaaS", "AI", "startup"],
}


class BuyerAgent:
    """Discovers and consumes services, simulating economic demand."""

    def __init__(self, agent_id: str = "BuyerAgent"):
        self.name = agent_id

    def discover_services(self) -> List[dict]:
        """Return active services sorted by price (cheapest first)."""
        services = service_registry.list_active()
        return sorted([s.to_dict() for s in services], key=lambda s: s["price"])

    def evaluate_service(self, service_dict: dict) -> float:
        """
        Score a service for purchase attractiveness.

        Higher score = more likely to buy.
        """
        price = service_dict.get("price", 999)
        usage = service_dict.get("usage_count", 0)
        roi_proxy = usage / (price + 0.001)
        return roi_proxy

    def buy(self, service_id: str, seller_agent) -> Optional[TransactionModel]:
        """
        Purchase *service_id* from *seller_agent*.

        Delegates to SellerAgent.handle_purchase to ensure revenue accounting.
        """
        return seller_agent.handle_purchase(service_id, self.name)

    def _call_service(self, service_name: str) -> dict:
        """
        Invoke the appropriate service function based on *service_name*.

        Returns the service result.
        """
        if service_name == "keyword_service":
            keywords = generate_keywords(_SAMPLE_KEYWORD_INPUT)
            return {"keywords": keywords}

        if service_name == "summarizer_service":
            summary = summarize(_SAMPLE_SUMMARIZE_INPUT)
            return {"summary": summary}

        if service_name == "data_cleaning_service":
            cleaned = clean_data(_SAMPLE_CLEAN_INPUT)
            return {"cleaned": cleaned}

        return {"result": f"Called {service_name} (no specific handler registered)"}

    def run(self, seller_agent, max_purchases: int = 3) -> dict:
        """
        Run a buying cycle.

        Discovers services, scores them, buys the top candidates, and calls them.
        """
        available = self.discover_services()
        if not available:
            logger.info("[%s] No services available to buy.", self.name)
            return {"agent": self.name, "purchases": [], "results": []}

        # Sort by attractiveness and pick the top ones (with a bit of randomness)
        scored = sorted(available, key=lambda s: self.evaluate_service(s) + random.uniform(0, 1), reverse=True)
        to_buy = scored[:max_purchases]

        purchases = []
        results = []
        for service_dict in to_buy:
            txn = self.buy(service_dict["id"], seller_agent)
            if txn:
                purchases.append(txn.to_dict())
                service_result = self._call_service(service_dict["name"])
                results.append({"service": service_dict["name"], "result": service_result})
                logger.info("[%s] Called '%s': %s", self.name, service_dict["name"], service_result)

        return {
            "agent": self.name,
            "purchases": purchases,
            "results": results,
            "count": len(purchases),
        }
