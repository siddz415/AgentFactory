"""
Builder Agent.

Creates and deploys new microservices based on specifications provided
by the MarketAnalystAgent, then registers them with the SellerAgent.
"""
import logging
from typing import List

from economy.service_registry import service_registry
from economy.pricing_engine import pricing_engine
from integrations.nevermined_client import register_service
from models.service_model import ServiceModel

logger = logging.getLogger(__name__)


class BuilderAgent:
    """Creates new microservices and registers them for sale."""

    def __init__(self):
        self.name = "BuilderAgent"

    def build(self, spec: dict) -> ServiceModel:
        """
        Build (or retrieve) a service from *spec*.

        Parameters
        ----------
        spec:
            Dict with keys: name, endpoint, description, demand_score (optional).

        Returns
        -------
        ServiceModel
            The newly created (or already existing) service.
        """
        service_name = spec["name"]
        endpoint = spec.get("endpoint", f"/services/{service_name}")
        description = spec.get("description", "")

        logger.info("[%s] Building service '%s'…", self.name, service_name)

        # Register in the service registry (idempotent)
        service = service_registry.register(
            name=service_name,
            endpoint=endpoint,
            price=0.02,
            description=description,
            seller_id=self.name,
        )

        # Register with Nevermined (returns a DID or mock ID)
        nv_id = register_service(service_name, service.price, description)
        logger.info("[%s] Nevermined DID for '%s': %s", self.name, service_name, nv_id)

        # Apply base pricing
        pricing_engine.set_base_price(service)

        logger.info("[%s] Service '%s' deployed at %s.", self.name, service_name, endpoint)
        return service

    def build_all(self, specs: List[dict]) -> List[ServiceModel]:
        """Build multiple services from a list of specs."""
        return [self.build(spec) for spec in specs]

    def run(self, opportunities: List[dict]) -> dict:
        """Run a build cycle for the provided market opportunities."""
        built = self.build_all(opportunities)
        return {
            "agent": self.name,
            "built": [s.to_dict() for s in built],
            "count": len(built),
        }
