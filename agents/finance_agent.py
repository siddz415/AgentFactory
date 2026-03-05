"""
Finance Agent.

Tracks revenue, cost, and ROI across all services.
Shuts down services that have shown negative ROI for multiple cycles.
"""
import logging
from typing import List

from database.db import db
from economy.pricing_engine import pricing_engine
from economy.roi_monitor import roi_monitor

logger = logging.getLogger(__name__)


class FinanceAgent:
    """Monitors financial health and enforces profitability rules."""

    def __init__(self):
        self.name = "FinanceAgent"

    def get_summary(self) -> dict:
        """Return a high-level financial summary."""
        services = db.list_services()
        transactions = db.list_transactions()

        total_revenue = sum(s.revenue for s in services)
        total_cost = sum(s.cost for s in services)
        total_roi = total_revenue - total_cost
        active_count = sum(1 for s in services if s.active)

        return {
            "total_revenue": round(total_revenue, 4),
            "total_cost": round(total_cost, 4),
            "total_roi": round(total_roi, 4),
            "total_transactions": len(transactions),
            "total_services": len(services),
            "active_services": active_count,
        }

    def evaluate_profitability(self) -> List[dict]:
        """
        Evaluate ROI for every active service and shut down losers.

        Returns a list of evaluation results.
        """
        results = roi_monitor.evaluate_all()
        for result in results:
            if result["action"] == "deactivated":
                logger.warning(
                    "[%s] Service '%s' was deactivated (ROI: $%.4f).",
                    self.name, result["name"], result["roi"],
                )
        return results

    def adjust_prices(self) -> List[dict]:
        """Re-run pricing engine across all active services."""
        return pricing_engine.evaluate_all()

    def run(self) -> dict:
        """Run a full finance cycle: evaluate ROI and adjust prices."""
        profitability = self.evaluate_profitability()
        price_adjustments = self.adjust_prices()
        summary = self.get_summary()

        logger.info(
            "[%s] Finance cycle complete. Revenue: $%.4f, ROI: $%.4f, Transactions: %d",
            self.name,
            summary["total_revenue"],
            summary["total_roi"],
            summary["total_transactions"],
        )

        return {
            "agent": self.name,
            "summary": summary,
            "profitability": profitability,
            "price_adjustments": price_adjustments,
        }
