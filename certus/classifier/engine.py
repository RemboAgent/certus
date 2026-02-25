"""LLM-powered record classifier. Tags records with type and sensitivity."""
import anthropic
import json
from ..connectors.base import Record

SYSTEM_PROMPT = """You are a data governance specialist. Given a description of a file or database table,
classify it into a record type and assess its sensitivity.

Respond with JSON only:
{
  "record_type": "<type>",
  "sensitivity": "high|medium|low",
  "contains_pii": true|false,
  "contains_phi": true|false,
  "description": "<one line explanation>",
  "suggested_owner": "<role, e.g. office_manager, attorney, dentist>"
}

Record types include: patient_record, client_file, employee_record, financial_record,
invoice, contract, correspondence, consent_form, imaging, insurance_claim,
audit_log, backup, general_document, unknown
"""


class Classifier:
    def __init__(self, api_key: str, model: str = "claude-3-haiku-20240307"):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def classify(self, record: Record) -> Record:
        """Classify a record in-place and return it."""
        prompt = f"Classify this data record:\n\nSource: {record.source}\nLocation: {record.location}\nPreview: {record.content_preview}"

        message = self.client.messages.create(
            model=self.model,
            max_tokens=256,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

        try:
            result = json.loads(message.content[0].text)
            record.record_type = result.get("record_type", "unknown")
            record.metadata.update({
                "sensitivity": result.get("sensitivity"),
                "contains_pii": result.get("contains_pii"),
                "contains_phi": result.get("contains_phi"),
                "classification_description": result.get("description"),
                "suggested_owner": result.get("suggested_owner"),
            })
        except (json.JSONDecodeError, IndexError):
            record.record_type = "unknown"

        return record
