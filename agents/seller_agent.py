"""
Seller Agent.

Lists microservices for sale on Nevermined, exposes endpoints,
meters API usage, and charges per request.
"""
import logging
from typing import List, Optional

from database.db import db
from economy.service_registry import service_registry
from economy.pricing_engine import pricing_engine
from integrations.nevermined_client import register_service, meter_usage, process_payment
from models.service_model import ServiceModel
from models.transaction_model import TransactionModel

logger = logging.getLogger(__name__)


class SellerAgent:
    """Lists services and processes incoming purchase requests."""

    def __init__(self):
        self.name = "SellerAgent"
        self._listed_ids: set = set()

    def list_service(self, service: ServiceModel) -> dict:
        """
        Create a Nevermined listing for *service*.

        Returns a listing receipt dict.
        """
        if service.id in self._listed_ids:
            logger.info("[%s] Service '%s' already listed.", self.name, service.name)
            return {"status": "already_listed", "service_id": service.id}

        nv_id = register_service(service.name, service.price, service.description)
        self._listed_ids.add(service.id)

        logger.info("[%s] Listed '%s' for $%.4f/request (Nevermined ID: %s).",
                    self.name, service.name, service.price, nv_id)
        return {
            "status": "listed",
            "service_id": service.id,
            "nevermined_id": nv_id,
            "price": service.price,
        }

    def list_all_active(self) -> List[dict]:
        """List every active service on Nevermined."""
        results = []
        for service in service_registry.list_active():
            results.append(self.list_service(service))
        return results

    def handle_purchase(self, service_id: str, buyer_id: str) -> Optional[TransactionModel]:
        """
        Process a purchase request: meter usage, charge the buyer, record revenue.

        Parameters
        ----------
        service_id:
            ID of the service being purchased.
        buyer_id:
            Identifier of the buying agent.

        Returns
        -------
        TransactionModel or None if the service is not found / inactive.
        """
        service = db.get_service(service_id)
        if not service or not service.active:
            logger.warning("[%s] Purchase rejected: service %s not found or inactive.", self.name, service_id)
            return None

        # Meter usage via Nevermined
        meter_usage(service_id)

        # Process payment
        receipt = process_payment(
            buyer=buyer_id,
            seller=self.name,
            amount=service.price,
            service_id=service_id,
        )

        # Update service revenue
        service_registry.record_usage(service_id, service.price)

        # Record transaction in DB
        txn = TransactionModel(
            buyer=buyer_id,
            seller=self.name,
            service=service.name,
            service_id=service_id,
            amount=service.price,
        )
        db.add_transaction(txn)

        # Re-evaluate pricing
        pricing_engine.evaluate(service)

        logger.info(
            "[%s] Purchase complete: %s bought '%s' for $%.4f (txn %s).",
            self.name, buyer_id, service.name, service.price, txn.id,
        )
        return txn

    def run(self) -> dict:
        """Run a listing cycle."""
        listings = self.list_all_active()
        return {
            "agent": self.name,
            "listings": listings,
            "count": len(listings),
        }
