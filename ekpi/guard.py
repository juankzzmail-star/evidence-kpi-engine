"""Anti-hallucination guard.

A value is accepted only if:
1. its quote appears verbatim in the cited document (case and accents ignored), and
2. the value's digits appear in that quote (thousands separators ignored).
"""

from __future__ import annotations

import re
import unicodedata


def normalize(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text.lower())
    no_marks = "".join(c for c in folded if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", no_marks).strip()


def format_number(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else str(value)


def quote_in_document(quote: str, document_text: str) -> bool:
    q = normalize(quote)
    return bool(q) and q in normalize(document_text)


def value_in_quote(value: float, quote: str) -> bool:
    digits = re.sub(r"\D", "", format_number(value))
    quote_digits = re.sub(r"\D", "", quote)
    return bool(digits) and digits in quote_digits


def is_grounded(value: float, quote: str, document_text: str) -> bool:
    return quote_in_document(quote, document_text) and value_in_quote(value, quote)


def find_span(quote: str, document_text: str) -> tuple[int, int] | None:
    """Exact character span of the quote in the document, when it matches without normalization."""
    idx = document_text.find(quote)
    return (idx, idx + len(quote)) if idx >= 0 else None
