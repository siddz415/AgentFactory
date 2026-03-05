"""Service model definition."""
from dataclasses import dataclass, field
from typing import Optional
import uuid


@dataclass
class ServiceModel:
    name: str
    endpoint: str
    price: float = 0.02
    revenue: float = 0.0
    cost: float = 0.0
    active: bool = True
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    usage_count: int = 0
    description: str = ""
    seller_id: Optional[str] = None

    @property
    def roi(self) -> float:
        return self.revenue - self.cost

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "endpoint": self.endpoint,
            "price": self.price,
            "revenue": self.revenue,
            "cost": self.cost,
            "active": self.active,
            "usage_count": self.usage_count,
            "description": self.description,
            "seller_id": self.seller_id,
            "roi": self.roi,
        }
