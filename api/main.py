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


# ── Lifespan: seed initial services on startup ────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("AgentFactory starting up — seeding initial services…")
    _run_agent_loop()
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


# ── Routes ────────────────────────────────────────────────────────────────────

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
        raise HTTPException(status_code=404, detail="Service not found or inactive.")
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
    return result


# ── Direct service endpoints ──────────────────────────────────────────────────

@app.post("/services/generate-keywords", summary="Generate keywords from text")
def api_generate_keywords(req: KeywordRequest):
    """Generate marketing keywords for the given text."""
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="'text' must not be empty.")
    keywords = generate_keywords(req.text)
    return {"keywords": keywords}


@app.post("/services/summarize", summary="Summarize long text")
def api_summarize(req: SummarizeRequest):
    """Summarize the provided text."""
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="'text' must not be empty.")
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
