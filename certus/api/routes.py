"""Certus FastAPI routes."""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import os

from ..connectors.filesystem import FilesystemConnector
from ..classifier.engine import Classifier
from ..retention.evaluator import RetentionEvaluator
from ..deletion.orchestrator import DeletionOrchestrator
from ..evidence.generator import EvidenceGenerator

app = FastAPI(title="Certus", version="0.1.0", description="Agentic data retention and deletion platform")

# --- Request/Response Models ---

class ScanRequest(BaseModel):
    path: str
    industry: str = "general"  # general | dental_medical | legal

class ApproveDeleteRequest(BaseModel):
    record_id: str
    approved_by: str = "user"


# --- In-memory state (replace with DB in v2) ---
_scan_results: dict = {}


# --- Routes ---

@app.get("/health")
def health():
    return {"status": "ok", "version": "0.1.0"}


@app.post("/scan")
def scan(req: ScanRequest):
    """Scan a directory, classify records, and evaluate retention eligibility."""
    connector = FilesystemConnector(req.path)
    try:
        connector.connect()
    except FileNotFoundError as e:
        raise HTTPException(status_code=400, detail=str(e))

    classifier = Classifier(api_key=os.environ["ANTHROPIC_API_KEY"])
    evaluator = RetentionEvaluator(industry=req.industry)

    results = []
    for record in connector.discover():
        classified = classifier.classify(record)
        verdict = evaluator.evaluate(classified)
        _scan_results[record.id] = (record, verdict, connector)
        results.append({
            "id": record.id,
            "location": record.location,
            "record_type": record.record_type,
            "age_years": verdict.age_years,
            "eligible_for_deletion": verdict.eligible_for_deletion,
            "reason": verdict.reason,
            "regulation": verdict.regulation,
        })

    eligible = sum(1 for r in results if r["eligible_for_deletion"])
    return {
        "total_scanned": len(results),
        "eligible_for_deletion": eligible,
        "records": results,
    }


@app.post("/delete")
def delete(req: ApproveDeleteRequest):
    """Execute deletion for an approved record and generate evidence."""
    if req.record_id not in _scan_results:
        raise HTTPException(status_code=404, detail="Record not found. Run /scan first.")

    record, verdict, connector = _scan_results[req.record_id]
    orchestrator = DeletionOrchestrator([connector])
    result = orchestrator.execute(verdict, approved_by=req.approved_by)

    generator = EvidenceGenerator(output_dir=os.environ.get("CERTUS_OUTPUT_DIR", "./evidence_output"))
    evidence = generator.generate(result)

    return {
        "outcome": evidence["outcome"],
        "record_id": record.id,
        "location": record.location,
        "fingerprint": evidence["fingerprint"],
        "evidence_generated": True,
    }


@app.get("/evidence")
def list_evidence():
    """List all generated evidence records."""
    output_dir = os.environ.get("CERTUS_OUTPUT_DIR", "./evidence_output")
    import glob, json
    files = glob.glob(f"{output_dir}/*.json")
    records = []
    for f in sorted(files, reverse=True)[:50]:
        with open(f) as fh:
            records.append(json.load(fh))
    return {"count": len(records), "records": records}
