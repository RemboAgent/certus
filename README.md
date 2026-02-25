# Certus

**Agentic data retention and deletion platform for small business compliance.**

Certus helps small practices (legal, dental, medical) discover what data they're holding, automatically flag records past their retention period, and execute deletion across all source systems — with a clean, defensible audit trail.

## Core Loop

```
Discover → Classify → Evaluate → Flag → Approve → Delete → Prove
```

1. **Discover** — connect to your data sources (file system, database, cloud storage)
2. **Classify** — AI tags each record type (patient record, invoice, employee file, etc.)
3. **Evaluate** — industry-specific retention frameworks determine what can go
4. **Flag** — eligible records surfaced for review, with reasoning
5. **Approve** — one-click approval initiates deletion across all connected systems
6. **Prove** — standardized, timestamped audit evidence generated automatically

## Target Industries (MVP)

- **Legal** — state bar retention rules, client file management
- **Dental / Medical** — HIPAA (6-year minimum retention), PHI handling
- **General small business** — CCPA, GDPR basics

## Project Structure

```
certus/
├── certus/
│   ├── connectors/       # Data source connectors
│   ├── classifier/       # LLM-based record classification
│   ├── retention/        # Retention rule evaluation engine
│   ├── frameworks/       # Industry retention rules (JSON)
│   ├── deletion/         # Deletion orchestration
│   ├── evidence/         # Audit trail generation
│   └── api/              # FastAPI backend
├── ui/                   # Frontend (phase 2)
├── tests/
├── run.py
└── requirements.txt
```

## Quickstart

```bash
pip install -r requirements.txt
cp .env.example .env
# configure your connectors in .env
python run.py
```

## Status

🚧 Early development — MVP in progress.
