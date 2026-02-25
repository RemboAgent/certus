"""Filesystem connector — scans local directories and file shares."""
import os
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Generator

from .base import BaseConnector, Record


# File extensions that likely contain sensitive records
SENSITIVE_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx",
    ".csv", ".txt", ".rtf", ".msg", ".eml",
    ".jpg", ".jpeg", ".png", ".tiff",  # scanned docs
}


class FilesystemConnector(BaseConnector):
    """Scans a directory tree for files likely containing sensitive records."""

    def __init__(self, root_path: str, extensions: set[str] | None = None):
        self.root_path = Path(root_path)
        self.extensions = extensions or SENSITIVE_EXTENSIONS

    def connect(self) -> None:
        if not self.root_path.exists():
            raise FileNotFoundError(f"Path not found: {self.root_path}")

    def discover(self) -> Generator[Record, None, None]:
        for path in self.root_path.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix.lower() not in self.extensions:
                continue

            stat = path.stat()
            record_id = hashlib.sha256(str(path).encode()).hexdigest()[:16]

            yield Record(
                id=record_id,
                source="filesystem",
                location=str(path),
                record_type="unknown",  # set by classifier
                content_preview=path.name,  # filename as preview; classifier reads more if needed
                created_at=datetime.fromtimestamp(stat.st_ctime),
                modified_at=datetime.fromtimestamp(stat.st_mtime),
                size_bytes=stat.st_size,
                metadata={"extension": path.suffix.lower(), "name": path.name},
            )

    def delete(self, record: Record) -> bool:
        try:
            Path(record.location).unlink()
            return True
        except Exception:
            return False

    def verify_deletion(self, record: Record) -> bool:
        return not Path(record.location).exists()
