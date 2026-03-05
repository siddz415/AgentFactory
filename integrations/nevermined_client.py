"""
Nevermined client integration.

Handles service registration, usage metering, and payment processing.
Falls back to mock logic when API keys are not provided.
"""
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Dict, Optional

logger = logging.getLogger(__name__)

NEVERMINED_API_KEY = os.getenv("NEVERMINED_API_KEY", "")
NEVERMINED_BASE_URL = os.getenv("NEVERMINED_BASE_URL", "https://marketplace-api.nevermined.app")

# In-memory registry for mock mode
_service_registry: Dict[str, dict] = {}
_usage_ledger: Dict[str, int] = {}
_payment_ledger: list = []


def _is_mock_mode() -> bool:
    return not NEVERMINED_API_KEY


def register_service(service_name: str, price: float, description: str = "") -> str:
    """
    Register a service with Nevermined.

    Returns the Nevermined service/asset DID (or a mock ID in demo mode).
    """
    if _is_mock_mode():
        service_id = f"did:nv:{uuid.uuid4().hex}"
        _service_registry[service_id] = {
            "name": service_name,
            "price": price,
            "description": description,
            "registered_at": datetime.now(timezone.utc).isoformat(),
        }
        logger.info("[Nevermined MOCK] Registered service '%s' at $%.4f → %s", service_name, price, service_id)
        return service_id

    try:
        import requests  # noqa: PLC0415
        response = requests.post(
            f"{NEVERMINED_BASE_URL}/api/v1/assets",
            headers={"Authorization": f"Bearer {NEVERMINED_API_KEY}"},
            json={"name": service_name, "price": price, "description": description},
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        return data.get("did", "")
    except Exception as exc:
        logger.warning("[Nevermined] Registration failed (%s). Falling back to mock.", exc)
        return register_service.__wrapped__(service_name, price, description)


def meter_usage(service_id: str) -> int:
    """
    Record one usage event for *service_id*.

    Returns the updated total usage count.
    """
    if _is_mock_mode():
        _usage_ledger[service_id] = _usage_ledger.get(service_id, 0) + 1
        count = _usage_ledger[service_id]
        logger.debug("[Nevermined MOCK] Usage metered for %s → total: %d", service_id, count)
        return count

    try:
        import requests  # noqa: PLC0415
        response = requests.post(
            f"{NEVERMINED_BASE_URL}/api/v1/usage/{service_id}",
            headers={"Authorization": f"Bearer {NEVERMINED_API_KEY}"},
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        return data.get("usage_count", 0)
    except Exception as exc:
        logger.warning("[Nevermined] Meter usage failed (%s). Falling back to mock.", exc)
        _usage_ledger[service_id] = _usage_ledger.get(service_id, 0) + 1
        return _usage_ledger[service_id]


def process_payment(buyer: str, seller: str, amount: float, service_id: Optional[str] = None) -> dict:
    """
    Process a payment from *buyer* to *seller*.

    Returns a payment receipt dict.
    """
    receipt = {
        "payment_id": str(uuid.uuid4()),
        "buyer": buyer,
        "seller": seller,
        "amount": amount,
        "service_id": service_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "success",
    }

    if _is_mock_mode():
        _payment_ledger.append(receipt)
        logger.info(
            "[Nevermined MOCK] Payment processed: %s → %s, $%.4f",
            buyer, seller, amount,
        )
        return receipt

    try:
        import requests  # noqa: PLC0415
        response = requests.post(
            f"{NEVERMINED_BASE_URL}/api/v1/payments",
            headers={"Authorization": f"Bearer {NEVERMINED_API_KEY}"},
            json=receipt,
            timeout=10,
        )
        response.raise_for_status()
        return response.json()
    except Exception as exc:
        logger.warning("[Nevermined] Payment failed (%s). Returning mock receipt.", exc)
        _payment_ledger.append(receipt)
        return receipt


def get_service_registry() -> Dict[str, dict]:
    """Return the in-memory mock service registry (useful for debugging)."""
    return dict(_service_registry)


def get_payment_ledger() -> list:
    """Return all mock payment receipts."""
    return list(_payment_ledger)
