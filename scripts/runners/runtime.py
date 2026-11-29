"""External run directory and source checksums, shared by the standalone backend scripts."""

import hashlib
import os
from pathlib import Path

ROOT = Path(os.environ.get("PDF_BENCHMARK_DATA", "../pdf-heading-benchmark-data")).expanduser().resolve()
REPO = Path(__file__).resolve().parents[2]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_sha256(*names: str) -> dict[str, str]:
    """Checksums of the code that defines a run, so an importer can verify it."""
    return {name: sha256(REPO / name) for name in names}
