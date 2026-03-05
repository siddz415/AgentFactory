"""
Pricing Engine — dynamically adjusts service prices based on demand signals.

Rules
-----
- Base price: $0.02 per request
- Low demand  (usage < LOW_THRESHOLD):  decrease price by STEP, floor $0.001
- High demand (usage > HIGH_THRESHOLD): increase price by STEP, ceiling $1.00
"""
import logging
from typing import List

from database.db import db
from models.service_model import ServiceModel

logger = logging.getLogger(__name__)

BASE_PRICE: float = 0.02
PRICE_STEP: float = 0.005
MIN_PRICE: float = 0.001
MAX_PRICE: float = 1.00
LOW_USAGE_THRESHOLD: int = 5
HIGH_USAGE_THRESHOLD: int = 20


class PricingEngine:
    """Adjusts service prices based on usage/demand."""

    def evaluate(self, service: ServiceModel) -> float:
        """
        Compute and apply a new price for *service*.

        Returns the updated price.
        """
        current_price = service.price
        usage = service.usage_count

        if usage < LOW_USAGE_THRESHOLD:
            new_price = max(MIN_PRICE, current_price - PRICE_STEP)
            action = "decreased"
        elif usage > HIGH_USAGE_THRESHOLD:
            new_price = min(MAX_PRICE, current_price + PRICE_STEP)
            action = "increased"
        else:
            new_price = current_price
            action = "unchanged"

        if new_price != current_price:
            service.price = new_price
            db.update_service(service)
            logger.info(
                "Price %s for '%s': $%.4f → $%.4f (usage=%d)",
                action, service.name, current_price, new_price, usage,
            )
        return new_price

    def evaluate_all(self) -> List[dict]:
        """Run price evaluation across every active service."""
        results = []
        for service in db.list_services(active_only=True):
            new_price = self.evaluate(service)
            results.append({"service_id": service.id, "name": service.name, "new_price": new_price})
        return results

    def set_base_price(self, service: ServiceModel) -> float:
        """Reset a service to the base price."""
        service.price = BASE_PRICE
        db.update_service(service)
        return BASE_PRICE


# Singleton
pricing_engine = PricingEngine()
