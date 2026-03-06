"""
AgentFactory — FastAPI application entry point.

Endpoints
---------
GET  /services          — list available services
POST /buy-service       — simulate an agent buying a service
GET  /economy           — return economy-wide metrics
POST /run-agents        — trigger a full autonomous agent loop
POST /services/generate-keywords  — call keyword service directly
POST /services/summarize          — call summarizer service directly
POST /services/clean-data         — call data-cleaning service directly
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agents.market_analyst_agent import MarketAnalystAgent
from agents.builder_agent import BuilderAgent
from agents.seller_agent import SellerAgent
from agents.buyer_agent import BuyerAgent
from agents.finance_agent import FinanceAgent
from database.db import db
from services.keyword_service import generate_keywords
from services.summarizer_service import summarize
from services.data_cleaning_service import clean_data

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ── Agent singletons ──────────────────────────────────────────────────────────
market_analyst = MarketAnalystAgent()
builder = BuilderAgent()
seller = SellerAgent()
buyer = BuyerAgent()
finance = FinanceAgent()
growth_history: List[dict] = []


# ── Lifespan: seed initial services on startup ────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("AgentFactory starting up — seeding initial services…")
    _run_agent_loop()
    _record_growth_snapshot("startup_seed")
    yield
    logger.info("AgentFactory shutting down.")


app = FastAPI(
    title="AgentFactory",
    description="Autonomous AI agent economy — agents create, sell, and buy microservices.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / Response models ─────────────────────────────────────────────────

class BuyServiceRequest(BaseModel):
    service_id: str
    buyer_id: str = "external_buyer"


class KeywordRequest(BaseModel):
    text: str


class SummarizeRequest(BaseModel):
    text: str
    max_sentences: int = 3


class CleanDataRequest(BaseModel):
    data: Any


class GrowthDemoRequest(BaseModel):
    cycles: int = 5
    label: str = "judge_demo"


# ── Helper ────────────────────────────────────────────────────────────────────

def _run_agent_loop() -> dict:
    """Execute one full autonomous agent loop and return a summary."""
    # 1. Market analysis
    market_result = market_analyst.run()
    opportunities = market_result.get("opportunities", [])

    # 2. Build missing services
    build_result = builder.run(opportunities)

    # 3. List services for sale
    seller_result = seller.run()

    # 4. Buyers purchase services
    buyer_result = buyer.run(seller)

    # 5. Finance evaluation
    finance_result = finance.run()

    return {
        "market_analyst": market_result,
        "builder": build_result,
        "seller": seller_result,
        "buyer": buyer_result,
        "finance": finance_result,
    }


def _get_growth_metrics() -> dict:
    """Compute economy growth metrics for demo/reporting purposes."""
    services = db.list_services()
    active_services = [service for service in services if service.active]

    total_revenue = sum(service.revenue for service in services)
    total_cost = sum(service.cost for service in services)
    total_roi = total_revenue - total_cost
    total_usage = sum(service.usage_count for service in services)
    total_transactions = db.total_transactions()

    top_service = None
    if services:
        top = max(services, key=lambda service: service.revenue)
        top_service = {
            "id": top.id,
            "name": top.name,
            "revenue": round(top.revenue, 4),
            "usage_count": top.usage_count,
        }

    # Simple, explainable index for demo storytelling.
    growth_index = round(
        (len(active_services) * 10.0)
        + (total_transactions * 2.0)
        + (total_revenue * 100.0),
        2,
    )

    return {
        "total_services": len(services),
        "active_services": len(active_services),
        "total_transactions": total_transactions,
        "total_usage": total_usage,
        "total_revenue": round(total_revenue, 4),
        "total_cost": round(total_cost, 4),
        "total_roi": round(total_roi, 4),
        "growth_index": growth_index,
        "top_service": top_service,
    }


def _record_growth_snapshot(label: str) -> dict:
    """Record a point-in-time snapshot of the economy."""
    snapshot = {
        "label": label,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **_get_growth_metrics(),
    }
    growth_history.append(snapshot)
    return snapshot


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/", summary="API root")
def root():
    """Return a friendly root response for base URL checks."""
    return {
        "name": "AgentFactory API",
        "status": "ok",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/services", summary="List all available services")
def list_services():
    """Return all active services in the registry."""
    services = db.list_services(active_only=True)
    return {"services": [s.to_dict() for s in services], "count": len(services)}


@app.post("/buy-service", summary="Buy a service (agent simulation)")
def buy_service(req: BuyServiceRequest):
    """Simulate an agent purchasing a service."""
    txn = seller.handle_purchase(req.service_id, req.buyer_id)
    if txn is None:
        raise HTTPException(
            status_code=404, detail="Service not found or inactive.")
    return {"transaction": txn.to_dict()}


@app.get("/economy", summary="Return economy-wide metrics")
def get_economy():
    """Return aggregated revenue, service counts, and transaction totals."""
    summary = finance.get_summary()
    return summary


@app.post("/run-agents", summary="Trigger the autonomous agent loop")
def run_agents():
    """Execute one full agent loop: analyse → build → sell → buy → finance."""
    result = _run_agent_loop()
    snapshot = _record_growth_snapshot("manual_cycle")
    return {"result": result, "snapshot": snapshot}


@app.post("/run-growth-demo", summary="Run multi-cycle autonomous growth demo")
def run_growth_demo(req: GrowthDemoRequest):
    """Run multiple autonomous cycles and return before/after growth deltas."""
    if req.cycles < 1 or req.cycles > 50:
        raise HTTPException(
            status_code=400, detail="'cycles' must be between 1 and 50.")

    before = _get_growth_metrics()
    cycle_summaries = []

    for cycle_number in range(1, req.cycles + 1):
        result = _run_agent_loop()
        snapshot = _record_growth_snapshot(f"{req.label}_cycle_{cycle_number}")
        cycle_summaries.append(
            {
                "cycle": cycle_number,
                "built_services": result["builder"]["count"],
                "purchases": result["buyer"]["count"],
                "total_transactions": snapshot["total_transactions"],
                "total_revenue": snapshot["total_revenue"],
                "growth_index": snapshot["growth_index"],
            }
        )

    after = _get_growth_metrics()
    delta = {
        "services_added": after["total_services"] - before["total_services"],
        "transactions_added": after["total_transactions"] - before["total_transactions"],
        "usage_added": after["total_usage"] - before["total_usage"],
        "revenue_added": round(after["total_revenue"] - before["total_revenue"], 4),
        "roi_change": round(after["total_roi"] - before["total_roi"], 4),
        "growth_index_change": round(after["growth_index"] - before["growth_index"], 2),
    }

    return {
        "label": req.label,
        "cycles": req.cycles,
        "before": before,
        "after": after,
        "delta": delta,
        "cycle_summaries": cycle_summaries,
    }


@app.get("/economy/growth", summary="Get current growth metrics")
def get_growth_metrics():
    """Return current economy growth metrics and latest snapshot."""
    latest = growth_history[-1] if growth_history else None
    return {
        "metrics": _get_growth_metrics(),
        "history_points": len(growth_history),
        "latest_snapshot": latest,
    }


@app.get("/economy/history", summary="Get growth history snapshots")
def get_growth_history(limit: int = 20):
    """Return recent growth snapshots for trend visualization."""
    if limit < 1 or limit > 200:
        raise HTTPException(
            status_code=400, detail="'limit' must be between 1 and 200.")
    return {"history": growth_history[-limit:], "count": min(limit, len(growth_history))}


# ── Direct service endpoints ──────────────────────────────────────────────────

@app.post("/services/generate-keywords", summary="Generate keywords from text")
def api_generate_keywords(req: KeywordRequest):
    """Generate marketing keywords for the given text."""
    if not req.text.strip():
        raise HTTPException(
            status_code=400, detail="'text' must not be empty.")
    keywords = generate_keywords(req.text)
    return {"keywords": keywords}


@app.post("/services/summarize", summary="Summarize long text")
def api_summarize(req: SummarizeRequest):
    """Summarize the provided text."""
    if not req.text.strip():
        raise HTTPException(
            status_code=400, detail="'text' must not be empty.")
    result = summarize(req.text, max_sentences=req.max_sentences)
    return {"summary": result}


@app.post("/services/clean-data", summary="Clean and normalize JSON data")
def api_clean_data(req: CleanDataRequest):
    """Clean and normalize the provided JSON data."""
    cleaned = clean_data(req.data)
    return {"cleaned": cleaned}


@app.get("/health", include_in_schema=False)
def health():
    return {"status": "ok"}
