# AgentFactory

AgentFactory is an autonomous AI business where agents create, sell, and buy microservices from other agents. The system simulates a functioning agent economy where agents make economic decisions such as pricing services, buying services from other agents, and shutting down unprofitable services.

## Architecture

```
agent-factory/
│
├── agents/
│   ├── market_analyst_agent.py   # Scans demand, recommends services to build
│   ├── builder_agent.py          # Generates and deploys new microservices
│   ├── seller_agent.py           # Lists services, meters usage, charges buyers
│   ├── buyer_agent.py            # Discovers and purchases services
│   └── finance_agent.py          # Tracks ROI, shuts down unprofitable services
│
├── services/
│   ├── keyword_service.py        # POST /services/generate-keywords
│   ├── summarizer_service.py     # POST /services/summarize
│   └── data_cleaning_service.py  # POST /services/clean-data
│
├── economy/
│   ├── service_registry.py       # Central catalogue of microservices
│   ├── pricing_engine.py         # Dynamic price adjustment based on demand
│   └── roi_monitor.py            # ROI tracking and service shutdown logic
│
├── integrations/
│   ├── nevermined_client.py      # Nevermined payment/metering integration
│   └── llm_provider.py           # LangChain/OpenAI abstraction layer
│
├── api/
│   └── main.py                   # FastAPI application
│
├── database/
│   └── db.py                     # In-memory database (swap for SQLite/Postgres)
│
├── models/
│   ├── service_model.py          # Service data model
│   └── transaction_model.py      # Transaction data model
│
├── dashboard/
│   └── simple_dashboard.py       # Terminal dashboard
│
├── requirements.txt
├── Dockerfile
└── README.md
```

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment (optional)

Create a `.env` file (or export variables) to enable real LLM and Nevermined integrations:

```env
OPENAI_API_KEY=sk-...          # Optional: uses stub LLM if not set
NEVERMINED_API_KEY=...         # Optional: uses mock payments if not set
NEVERMINED_BASE_URL=https://marketplace-api.nevermined.app
```

### 3. Run the server

```bash
uvicorn api.main:app --reload
```

The server starts at `http://localhost:8000`. On startup it automatically runs one agent loop to seed the service registry.

### 4. Simulate the economy

**Trigger an agent loop:**

```bash
curl -X POST http://localhost:8000/run-agents
```

**List available services:**

```bash
curl http://localhost:8000/services
```

**Buy a service:**

```bash
curl -X POST http://localhost:8000/buy-service \
  -H "Content-Type: application/json" \
  -d '{"service_id": "<id from /services>", "buyer_id": "test_buyer"}'
```

**Check economy metrics:**

```bash
curl http://localhost:8000/economy
```

**Run judge-ready autonomous growth demo (multi-cycle):**

```bash
curl -X POST http://localhost:8000/run-growth-demo \
  -H "Content-Type: application/json" \
  -d '{"cycles": 6, "label": "judge_live"}'

curl http://localhost:8000/economy/growth
curl "http://localhost:8000/economy/history?limit=10"
```

**Call a service directly:**

```bash
# Keyword generation
curl -X POST http://localhost:8000/services/generate-keywords \
  -H "Content-Type: application/json" \
  -d '{"text": "startup marketing platform"}'

# Text summarization
curl -X POST http://localhost:8000/services/summarize \
  -H "Content-Type: application/json" \
  -d '{"text": "Long text to summarize..."}'

# Data cleaning
curl -X POST http://localhost:8000/services/clean-data \
  -H "Content-Type: application/json" \
  -d '{"data": {"FirstName": "  Alice  ", "LastName": null, "Tags": ["AI", "AI", "SaaS"]}}'
```

### 5. Terminal dashboard

```bash
python dashboard/simple_dashboard.py --url http://localhost:8000 --interval 5
```

### 6. Run with Docker

```bash
docker build -t agent-factory .
docker run -p 8000:8000 \
  -e OPENAI_API_KEY=sk-... \
  -e NEVERMINED_API_KEY=... \
  agent-factory
```

## API Reference

| Method | Path                          | Description                                    |
| ------ | ----------------------------- | ---------------------------------------------- |
| GET    | `/services`                   | List all active services                       |
| POST   | `/buy-service`                | Purchase a service (agent simulation)          |
| GET    | `/economy`                    | Economy-wide metrics                           |
| POST   | `/run-agents`                 | Trigger full autonomous agent loop             |
| POST   | `/run-growth-demo`            | Run multi-cycle autonomous growth simulation   |
| GET    | `/economy/growth`             | Current growth metrics + latest snapshot       |
| GET    | `/economy/history`            | Historical growth snapshots for trend analysis |
| POST   | `/services/generate-keywords` | Generate keywords from text                    |
| POST   | `/services/summarize`         | Summarize long text                            |
| POST   | `/services/clean-data`        | Clean/normalize JSON data                      |

Interactive docs available at `http://localhost:8000/docs`.

## Agent Loop

Each call to `POST /run-agents` (or on startup) executes:

1. **MarketAnalystAgent** — scans demand and identifies services to build
2. **BuilderAgent** — deploys missing services and registers them
3. **SellerAgent** — lists all active services on Nevermined
4. **BuyerAgent** — discovers services, compares price/performance, buys top candidates
5. **FinanceAgent** — evaluates ROI, adjusts prices, shuts down unprofitable services

## Nevermined Integration

When `NEVERMINED_API_KEY` is not set the system runs in **mock mode**: service registration, usage metering, and payments are all simulated in-memory, making the project fully runnable without any external accounts.

## Pricing Engine

- Base price: **$0.02** per request
- **Low demand** (< 5 uses): price decreases by $0.005 (floor $0.001)
- **High demand** (> 20 uses): price increases by $0.005 (ceiling $1.00)

## ROI Monitor

`ROI = revenue − cost`

If a service has negative ROI for **3 consecutive** finance cycles, the FinanceAgent automatically deactivates it.

## Judge-Ready Demo Flow (60 seconds)

1. Show baseline:

```bash
curl http://localhost:8000/economy/growth
```

2. Run autonomous multi-cycle growth:

```bash
curl -X POST http://localhost:8000/run-growth-demo \
  -H "Content-Type: application/json" \
  -d '{"cycles": 8, "label": "final_pitch"}'
```

3. Show measurable expansion over time:

```bash
curl "http://localhost:8000/economy/history?limit=8"
```

Narrative: the agent economy identifies opportunities, deploys services, executes transactions, adapts prices, and compounds growth autonomously across cycles.
