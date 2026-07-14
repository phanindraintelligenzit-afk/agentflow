# AgentFlow

**Enterprise AI Agent Orchestration Platform**

A production-ready platform for building, deploying, and managing LangGraph-based AI agents that automate complex enterprise workflows including order-to-cash, reconciliation, SIM lifecycle, DMS integration, and cross-system synchronization.

## Features

- **Agent Marketplace** - Discover, install, and manage pre-built enterprise agents
- **Workflow Orchestration** - LangGraph-powered agent runtime with human-in-the-loop
- **Multi-tenant Architecture** - Organizations, projects, RBAC, audit logging
- **Real-time Execution Monitoring** - SSE streaming, step-by-step tracing, retry logic
- **Human-in-the-Loop** - Approval workflows, exception handling, manual interventions
- **Agent Templates** - 5 pre-built agents: Order-to-Cash, Reconciliation, SIM Lifecycle, DMS Integration, Cross-System Sync

## Pre-built Agents

| Agent | Category | Description |
|-------|----------|-------------|
| Order-to-Cash Orchestrator | Finance | End-to-end order → fulfillment → invoice → payment → reconciliation |
| Cross-System Reconciliation | Finance | Automated data reconciliation with ML-powered matching |
| SIM/eSIM Lifecycle | Telecom | Provisioning, activation, suspension, deactivation, audit trail |
| DMS Integration | Automotive | Dealer Management System sync (CDK, Reynolds, Dealertrack) |
| Cross-System Sync | Platform | Real-time CDC sync with CRDT conflict resolution |

## Quick Start

```bash
# Clone and start with Docker Compose
git clone https://github.com/phanindraintelligenzit-afk/agentflow.git
cd agentflow
docker-compose up -d

# Access the platform
# Frontend: http://localhost:3000
# API Docs: http://localhost:8000/docs
```

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌──────────────┐     ┌─────────┐
│  React/TS   │◄───►│  FastAPI    │◄───►│  PostgreSQL  │     │  Redis  │
│  Frontend   │     │  Backend    │     │  + pgvector  │     │  Cache  │
└─────────────┘     └──────┬──────┘     └──────────────┘     └─────────┘
                           │
                    ┌──────┴──────┐
                    │  LangGraph  │
                    │  Runtime    │
                    └──────┬──────┘
                           │
          ┌────────────────┼────────────────┐
          ▼                ▼                ▼
    ┌────────────┐  ┌────────────┐  ┌────────────┐
    │ Order-to-  │  │ Reconcil-  │  │ SIM        │
    │ Cash Agent │  │ iation     │  │ Lifecycle  │
    └────────────┘  └────────────┘  └────────────┘
          ▼                ▼                ▼
    ┌────────────┐  ┌────────────┐  ┌────────────┐
    │ DMS        │  │ Cross-Sys  │  │ Custom     │
    │ Integration│  │ Sync Agent │  │ Agents     │
    └────────────┘  └────────────┘  └────────────┘
```

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy 2.0, Alembic, LangGraph, LangChain, Pydantic
- **Frontend**: React 18, TypeScript, Vite, TanStack Query, Zustand, Tailwind CSS, shadcn/ui
- **Database**: PostgreSQL 16 + pgvector
- **Cache/Queue**: Redis 7
- **Auth**: JWT + OAuth2 (GitHub, Google, OIDC)
- **Container**: Docker, Docker Compose

## Development

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

## API Documentation

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## License

MIT License - see LICENSE file for details.