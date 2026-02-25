"""Retention rule evaluator — determines if a record is eligible for deletion."""
import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from ..connectors.base import Record

FRAMEWORKS_DIR = Path(__file__).parent.parent / "frameworks"


@dataclass
class RetentionVerdict:
    record: Record
    eligible_for_deletion: bool
    reason: str
    retention_years: int | None
    age_years: float | None
    regulation: str | None
    rule_matched: str | None


class RetentionEvaluator:
    def __init__(self, industry: str = "general"):
        self.industry = industry
        self.framework = self._load_framework(industry)

    def _load_framework(self, industry: str) -> dict:
        path = FRAMEWORKS_DIR / f"{industry}.json"
        if not path.exists():
            path = FRAMEWORKS_DIR / "general.json"
        with open(path) as f:
            return json.load(f)

    def evaluate(self, record: Record) -> RetentionVerdict:
        rule = self._find_rule(record.record_type)
        retention_years = rule["retention_years"] if rule else self.framework["default_retention_years"]
        regulation = self.framework["regulation"]
        rule_note = rule["note"] if rule else "Default retention period applied."

        # Determine record age
        reference_date = record.modified_at or record.created_at
        if reference_date is None:
            return RetentionVerdict(
                record=record,
                eligible_for_deletion=False,
                reason="Cannot determine record age — no creation or modification date available.",
                retention_years=retention_years,
                age_years=None,
                regulation=regulation,
                rule_matched=rule_note,
            )

        age_days = (datetime.now() - reference_date).days
        age_years = age_days / 365.25
        cutoff_years = retention_years

        eligible = age_years >= cutoff_years

        return RetentionVerdict(
            record=record,
            eligible_for_deletion=eligible,
            reason=(
                f"Record is {age_years:.1f} years old. Retention requirement: {retention_years} years. "
                + ("Eligible for deletion." if eligible else "Must be retained.")
            ),
            retention_years=retention_years,
            age_years=round(age_years, 2),
            regulation=regulation,
            rule_matched=rule_note,
        )

    def _find_rule(self, record_type: str) -> dict | None:
        for rule in self.framework.get("rules", []):
            if rule["record_type"] == record_type:
                return rule
        return None
