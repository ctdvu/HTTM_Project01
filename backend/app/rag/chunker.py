"""Token-bounded page chunker with overlap and SHA-256 content hashing."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class Unit:
    text: str
    page: int | None
    section: str


def lexical_token_count(text: str) -> int:
    """Count word/number tokens for chunk boundary enforcement."""
    return len(re.findall(r"\w+", text, flags=re.UNICODE))


def _text_blocks(text: str, page: int | None, initial_section: str) -> list[Unit]:
    paragraphs = [p.strip() for p in re.split(r"\n{2,}|\n", text) if p.strip()]
    return [Unit(text=p, page=page, section=initial_section) for p in paragraphs]


def _split_oversized_unit(unit: Unit, split_limit: int, counter: Callable[[str], int]) -> list[Unit]:
    if counter(unit.text) <= split_limit:
        return [unit]
    words = unit.text.split()
    pieces: list[Unit] = []
    step = max(1, split_limit)
    for start in range(0, len(words), step):
        segment = " ".join(words[start : start + step]).strip()
        if segment:
            pieces.append(Unit(text=segment, page=unit.page, section=unit.section))
    return pieces


def chunk_page(
    text: str,
    page: int | None = None,
    *,
    min_tokens: int = 350,
    max_tokens: int = 600,
    overlap_tokens: int = 70,
    token_counter: Callable[[str], int] | None = None,
    initial_section: str = "",
) -> list[dict[str, Any]]:
    """Split a document page into overlapping chunks while preserving section provenance."""
    if not 60 <= overlap_tokens <= 80:
        raise ValueError("Chunk overlap must be between 60 and 80 tokens.")
    if min_tokens < 1 or max_tokens < min_tokens:
        raise ValueError("Chunk token bounds are invalid.")
    counter = token_counter or lexical_token_count
    units = _text_blocks(text, page, initial_section)
    split_limit = max(1, max_tokens - overlap_tokens)
    expanded = [piece for unit in units for piece in _split_oversized_unit(unit, split_limit, counter)]
    output: list[dict[str, Any]] = []
    current: list[Unit] = []
    prefix = ""

    def record(chunk_units: list[Unit], overlap: str) -> dict[str, Any]:
        body_parts = ([overlap] if overlap else []) + [unit.text for unit in chunk_units]
        body = "\n".join(part for part in body_parts if part).strip()
        sections = list(dict.fromkeys(unit.section for unit in chunk_units if unit.section))
        if overlap and not sections:
            sections = list(dict.fromkeys(unit.section for unit in units if unit.section))[-1:]
        return {
            "text": body,
            "page": page,
            "section": " / ".join(sections) if sections else initial_section or None,
            "token_count": counter(body),
            "content_hash": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        }

    for piece in expanded:
        candidate_text = "\n".join(([prefix] if prefix else []) + [u.text for u in current] + [piece.text])
        if current and counter(candidate_text) > max_tokens:
            flushed = record(current, prefix)
            output.append(flushed)
            tail_words = flushed["text"].split()
            prefix = " ".join(tail_words[-overlap_tokens:]) if len(tail_words) > overlap_tokens else flushed["text"]
            current = [piece]
        else:
            current.append(piece)

    if current:
        output.append(record(current, prefix))
    return output
