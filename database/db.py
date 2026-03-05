"""
Database layer for AgentFactory.

Uses an in-memory store for demo purposes (easily replaceable with SQLite/Postgres).
"""
from typing import Dict, List, Optional
from models.service_model import ServiceModel
from models.transaction_model import TransactionModel


class Database:
    """Simple in-memory database for demo purposes."""

    def __init__(self):
        self._services: Dict[str, ServiceModel] = {}
        self._transactions: Dict[str, TransactionModel] = {}

    # ── Services ──────────────────────────────────────────────────────────────

    def add_service(self, service: ServiceModel) -> ServiceModel:
        self._services[service.id] = service
        return service

    def get_service(self, service_id: str) -> Optional[ServiceModel]:
        return self._services.get(service_id)

    def get_service_by_name(self, name: str) -> Optional[ServiceModel]:
        for service in self._services.values():
            if service.name == name:
                return service
        return None

    def list_services(self, active_only: bool = False) -> List[ServiceModel]:
        services = list(self._services.values())
        if active_only:
            services = [s for s in services if s.active]
        return services

    def update_service(self, service: ServiceModel) -> ServiceModel:
        self._services[service.id] = service
        return service

    def delete_service(self, service_id: str) -> bool:
        if service_id in self._services:
            del self._services[service_id]
            return True
        return False

    def deactivate_service(self, service_id: str) -> bool:
        service = self._services.get(service_id)
        if service:
            service.active = False
            return True
        return False

    # ── Transactions ──────────────────────────────────────────────────────────

    def add_transaction(self, transaction: TransactionModel) -> TransactionModel:
        self._transactions[transaction.id] = transaction
        return transaction

    def get_transaction(self, transaction_id: str) -> Optional[TransactionModel]:
        return self._transactions.get(transaction_id)

    def list_transactions(self) -> List[TransactionModel]:
        return list(self._transactions.values())

    def list_transactions_for_service(self, service_id: str) -> List[TransactionModel]:
        return [t for t in self._transactions.values() if t.service_id == service_id]

    # ── Metrics ───────────────────────────────────────────────────────────────

    def total_revenue(self) -> float:
        return sum(s.revenue for s in self._services.values())

    def total_transactions(self) -> int:
        return len(self._transactions)

    def active_service_count(self) -> int:
        return sum(1 for s in self._services.values() if s.active)


# Global singleton database instance
db = Database()
