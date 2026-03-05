"""
Service Registry — central catalogue of all deployed microservices.
"""
import logging
from typing import List, Optional

from database.db import db
from models.service_model import ServiceModel

COST_RATIO: float = 0.4  # fraction of revenue allocated to cost

logger = logging.getLogger(__name__)


class ServiceRegistry:
    """Central registry that tracks all known microservices."""

    def register(
        self,
        name: str,
        endpoint: str,
        price: float = 0.02,
        description: str = "",
        seller_id: Optional[str] = None,
    ) -> ServiceModel:
        """Register a new service (or return the existing one if already registered)."""
        existing = db.get_service_by_name(name)
        if existing:
            logger.info("Service '%s' already registered (id=%s).", name, existing.id)
            return existing

        service = ServiceModel(
            name=name,
            endpoint=endpoint,
            price=price,
            description=description,
            seller_id=seller_id,
        )
        db.add_service(service)
        logger.info("Registered new service '%s' at %s (id=%s).", name, endpoint, service.id)
        return service

    def list_active(self) -> List[ServiceModel]:
        """Return all active services."""
        return db.list_services(active_only=True)

    def list_all(self) -> List[ServiceModel]:
        """Return every service regardless of status."""
        return db.list_services()

    def get(self, service_id: str) -> Optional[ServiceModel]:
        return db.get_service(service_id)

    def deactivate(self, service_id: str) -> bool:
        success = db.deactivate_service(service_id)
        if success:
            logger.info("Deactivated service %s.", service_id)
        return success

    def update_price(self, service_id: str, new_price: float) -> Optional[ServiceModel]:
        service = db.get_service(service_id)
        if service:
            service.price = max(0.001, new_price)
            db.update_service(service)
            logger.info("Updated price for service %s to $%.4f.", service_id, new_price)
        return service

    def record_usage(self, service_id: str, revenue: float) -> Optional[ServiceModel]:
        """Increment usage counter and add revenue for a service."""
        service = db.get_service(service_id)
        if service:
            service.usage_count += 1
            service.revenue += revenue
            service.cost += revenue * COST_RATIO
            db.update_service(service)
        return service


# Singleton
service_registry = ServiceRegistry()
