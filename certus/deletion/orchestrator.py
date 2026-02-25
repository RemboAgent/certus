"""Deletion orchestrator — executes and verifies deletion across connectors."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING

from ..connectors.base import BaseConnector, Record
from ..retention.evaluator import RetentionVerdict

if TYPE_CHECKING:
    pass


@dataclass
class DeletionResult:
    record: Record
    verdict: RetentionVerdict
    approved_by: str
    approved_at: datetime
    deletion_attempted: bool
    deletion_succeeded: bool
    verification_passed: bool
    error: str | None = None


class DeletionOrchestrator:
    def __init__(self, connectors: list[BaseConnector]):
        self.connectors = {type(c).__name__: c for c in connectors}

    def execute(
        self,
        verdict: RetentionVerdict,
        approved_by: str = "user",
    ) -> DeletionResult:
        """Execute deletion for an approved record. Returns a DeletionResult."""

        now = datetime.utcnow()
        record = verdict.record

        if not verdict.eligible_for_deletion:
            return DeletionResult(
                record=record,
                verdict=verdict,
                approved_by=approved_by,
                approved_at=now,
                deletion_attempted=False,
                deletion_succeeded=False,
                verification_passed=False,
                error="Record is not eligible for deletion per retention policy.",
            )

        # Route to the right connector
        connector_name = f"{record.source.capitalize()}Connector"
        connector = self.connectors.get(connector_name)

        if connector is None:
            # Try by source name directly
            connector = next(
                (c for c in self.connectors.values() if record.source in type(c).__name__.lower()),
                None,
            )

        if connector is None:
            return DeletionResult(
                record=record,
                verdict=verdict,
                approved_by=approved_by,
                approved_at=now,
                deletion_attempted=False,
                deletion_succeeded=False,
                verification_passed=False,
                error=f"No connector found for source: {record.source}",
            )

        success = connector.delete(record)
        verified = connector.verify_deletion(record) if success else False

        return DeletionResult(
            record=record,
            verdict=verdict,
            approved_by=approved_by,
            approved_at=now,
            deletion_attempted=True,
            deletion_succeeded=success,
            verification_passed=verified,
        )
