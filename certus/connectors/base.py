"""Base connector interface for all data sources."""
from abc import ABC, abstractmethod
from typing import Generator
from dataclasses import dataclass
from datetime import datetime


@dataclass
class Record:
    """A discovered data record from any source."""
    id: str
    source: str          # connector name
    location: str        # file path, table name, etc.
    record_type: str     # classified type (set by classifier)
    content_preview: str # snippet for classification (no full PII in memory)
    created_at: datetime | None
    modified_at: datetime | None
    size_bytes: int | None
    metadata: dict       # source-specific extras


class BaseConnector(ABC):
    """All connectors implement this interface."""

    @abstractmethod
    def connect(self) -> None:
        """Establish connection to the data source."""
        ...

    @abstractmethod
    def discover(self) -> Generator[Record, None, None]:
        """Yield records from the data source."""
        ...

    @abstractmethod
    def delete(self, record: Record) -> bool:
        """Delete a record. Returns True on success."""
        ...

    @abstractmethod
    def verify_deletion(self, record: Record) -> bool:
        """Confirm a record no longer exists."""
        ...
