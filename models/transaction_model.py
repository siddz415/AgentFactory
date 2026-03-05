"""Transaction model definition."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import uuid


@dataclass
class TransactionModel:
    buyer: str
    seller: str
    service: str
    amount: float
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    service_id: str = ""
    status: str = "completed"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "buyer": self.buyer,
            "seller": self.seller,
            "service": self.service,
            "service_id": self.service_id,
            "amount": self.amount,
            "timestamp": self.timestamp.isoformat(),
            "status": self.status,
        }
