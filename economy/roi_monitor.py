"""
ROI Monitor — tracks service profitability and flags/deactivates losing services.

ROI = revenue - cost

If a service shows negative ROI for NEGATIVE_ROI_CYCLES consecutive evaluation
cycles it is deactivated by the FinanceAgent.
"""
import logging
from typing import Dict, List

from database.db import db
from models.service_model import ServiceModel

logger = logging.getLogger(__name__)

NEGATIVE_ROI_CYCLES: int = 3  # how many bad cycles before shutdown


class ROIMonitor:
    """Tracks consecutive negative-ROI cycles per service."""

    def __init__(self):
        self._negative_cycles: Dict[str, int] = {}

    def evaluate(self, service: ServiceModel) -> dict:
        """
        Evaluate the ROI of *service* and record the cycle result.

        Returns a status dict describing the evaluation outcome.
        """
        roi = service.roi
        status = {
            "service_id": service.id,
            "name": service.name,
            "roi": roi,
            "revenue": service.revenue,
            "cost": service.cost,
            "action": "ok",
        }

        if roi < 0:
            self._negative_cycles[service.id] = self._negative_cycles.get(service.id, 0) + 1
            cycles = self._negative_cycles[service.id]
            logger.warning(
                "Service '%s' has negative ROI ($%.4f) for %d/%d cycles.",
                service.name, roi, cycles, NEGATIVE_ROI_CYCLES,
            )
            if cycles >= NEGATIVE_ROI_CYCLES:
                db.deactivate_service(service.id)
                status["action"] = "deactivated"
                logger.warning("Service '%s' deactivated due to sustained negative ROI.", service.name)
            else:
                status["action"] = f"warning ({cycles}/{NEGATIVE_ROI_CYCLES})"
        else:
            # Reset counter on positive ROI
            self._negative_cycles[service.id] = 0

        return status

    def evaluate_all(self) -> List[dict]:
        """Evaluate every active service."""
        results = []
        for service in db.list_services(active_only=True):
            results.append(self.evaluate(service))
        return results

    def get_negative_cycles(self, service_id: str) -> int:
        return self._negative_cycles.get(service_id, 0)

    def reset(self, service_id: str) -> None:
        self._negative_cycles.pop(service_id, None)


# Singleton
roi_monitor = ROIMonitor()
