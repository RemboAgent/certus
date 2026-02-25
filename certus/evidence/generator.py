"""Evidence generator — produces standardized, timestamped audit records."""
import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path

from ..deletion.orchestrator import DeletionResult


class EvidenceGenerator:
    def __init__(self, output_dir: str = "./evidence_output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate(self, result: DeletionResult) -> dict:
        """Generate a structured evidence record and write it to disk."""

        evidence = {
            "certus_version": "0.1.0",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "record": {
                "id": result.record.id,
                "source": result.record.source,
                "location": result.record.location,
                "record_type": result.record.record_type,
                "created_at": result.record.created_at.isoformat() if result.record.created_at else None,
                "modified_at": result.record.modified_at.isoformat() if result.record.modified_at else None,
                "size_bytes": result.record.size_bytes,
            },
            "retention_verdict": {
                "eligible_for_deletion": result.verdict.eligible_for_deletion,
                "reason": result.verdict.reason,
                "retention_years": result.verdict.retention_years,
                "age_years": result.verdict.age_years,
                "regulation": result.verdict.regulation,
                "rule_matched": result.verdict.rule_matched,
            },
            "deletion": {
                "approved_by": result.approved_by,
                "approved_at": result.approved_at.isoformat(),
                "attempted": result.deletion_attempted,
                "succeeded": result.deletion_succeeded,
                "verified": result.verification_passed,
                "error": result.error,
            },
            "outcome": "DELETED" if result.verification_passed else (
                "FAILED" if result.deletion_attempted else "SKIPPED"
            ),
        }

        # Fingerprint the evidence record itself
        content = json.dumps(evidence, sort_keys=True).encode()
        evidence["fingerprint"] = hashlib.sha256(content).hexdigest()

        # Write to disk
        filename = f"{result.record.id}_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
        out_path = self.output_dir / filename
        with open(out_path, "w") as f:
            json.dump(evidence, f, indent=2)

        return evidence
