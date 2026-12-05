"""Load a month of source documents and split them into paragraph chunks with offsets."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

TEXT_SUFFIXES = {".md", ".txt"}


@dataclass(frozen=True)
class Document:
    id: str  # file name, e.g. "finance_summary.md"
    text: str


@dataclass(frozen=True)
class Chunk:
    doc_id: str
    start: int  # character offset in the document
    end: int
    text: str


def load_month(docs_dir: Path, month: str) -> list[Document]:
    """Read every text document for a month (YYYY-MM). Unreadable files are skipped, not invented."""
    folder = docs_dir / month
    if not folder.is_dir():
        raise FileNotFoundError(f"No documents for month {month!r} in {docs_dir}")
    docs = []
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if text.strip():
            docs.append(Document(id=path.name, text=text))
    return docs


def chunk(doc: Document) -> list[Chunk]:
    """Split on blank lines. Offsets point back into the original text, so quotes stay traceable."""
    chunks = []
    for match in re.finditer(r"\S(?:.*?)(?=\n\s*\n|\Z)", doc.text, flags=re.DOTALL):
        piece = match.group(0).strip()
        if piece:
            chunks.append(Chunk(doc.id, match.start(), match.start() + len(piece), piece))
    return chunks
