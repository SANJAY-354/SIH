# Industrial Approval and Compliance Intelligence Platform - Backend

Production-grade, asynchronous backend platform built with **Python 3.12+**, **FastAPI**, **SQLAlchemy 2.0**, **Pydantic v2**, **Alembic**, **PostgreSQL/Supabase**, **Neo4j Knowledge Graph**, **OpenAI & RAG Support**, and **PyMuPDF Document/OCR Processing**.

---

## 🏗️ Architecture Overview

```
/backend
  ├── app/
  │   ├── api/              # API router and versioned endpoints (/api/v1)
  │   │   ├── v1/
  │   │   │   ├── endpoints/
  │   │   │   │   ├── __init__.py
  │   │   │   │   └── health.py
  │   │   │   └── api.py
  │   │   └── __init__.py
  │   ├── core/             # Configuration, logging, errors, security & DB session
  │   │   ├── config.py
  │   │   ├── database.py
  │   │   ├── errors.py
  │   │   ├── logging.py
  │   │   └── security.py
  │   ├── models/           # SQLAlchemy ORM models
  │   │   └── base.py
  │   ├── schemas/          # Pydantic validation schemas
  │   │   ├── base.py
  │   │   └── health.py
  │   ├── services/         # Business logic layer
  │   │   └── base.py
  │   ├── repositories/     # Data access layer (CRUD)
  │   │   └── base.py
  │   ├── rules/            # Compliance rules evaluation engine
  │   │   └── engine.py
  │   ├── ai/               # OpenAI client & RAG retrieval abstractions
  │   │   ├── openai_client.py
  │   │   └── rag.py
  │   ├── graph/            # Neo4j knowledge graph client & queries
  │   │   └── neo4j_client.py
  │   ├── documents/        # PyMuPDF parser & OCR engine abstraction
  │   │   ├── parser.py
  │   │   └── ocr.py
  │   ├── workflows/        # Approval workflow state machines
  │   │   └── engine.py
  │   ├── main.py           # FastAPI application entrypoint & lifecycle
  │   └── __init__.py
  ├── tests/                # Pytest integration & unit tests
  │   ├── conftest.py
  │   └── test_health.py
  ├── alembic/              # Database migration scripts
  ├── .env.example          # Environment variables template
  ├── Dockerfile            # Container build specification
  ├── requirements.txt      # Python dependencies
  └── README.md
```

---

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.12 or higher (Python 3.13 supported)
- Virtual environment manager (`venv`)
- PostgreSQL / Supabase (Optional for local dev with SQLite fallback)
- Neo4j instance (Optional)

### 2. Setup Virtual Environment
```bash
# Windows
py -3 -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy `.env.example` to `.env` and adjust the variables:
```bash
cp .env.example .env
```

### 5. Run the Server
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- API Base URL: `http://localhost:8000/api/v1`
- Interactive OpenAPI Docs: `http://localhost:8000/docs`
- Redoc Alternative Docs: `http://localhost:8000/redoc`
- Health Check: `http://localhost:8000/api/v1/health`

---

## 🧪 Running Tests
```bash
pytest
```

---

## 🐳 Docker Deployment
```bash
docker build -t compliance-backend .
docker run -p 8000:8000 --env-file .env compliance-backend
```
