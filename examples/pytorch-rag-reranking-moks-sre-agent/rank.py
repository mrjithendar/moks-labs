"""What happens around the model: which passages get its time, and the order that comes out. No model and no network.

A row is one passage that search found, already in search's own order.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

PER_DOCUMENT = 4
# Error codes, resource names, paths: a reader who types one wants the passage that holds exactly that.
IDENTIFIER = re.compile(r"\b(?:[A-Za-z0-9]+(?:[-_.:/][A-Za-z0-9]+)+|[A-Z]+[a-z]+[A-Z][A-Za-z0-9]*|[A-Z]{2,}[a-z]+[A-Za-z0-9]*|[A-Z][a-z]+(?:[A-Z][a-z0-9]*)+|[a-z]+[A-Z][A-Za-z0-9]*|[A-Za-z]+[0-9]+[A-Za-z0-9]*|[0-9]+[A-Za-z]+[A-Za-z0-9]*)")


@dataclass(frozen=True)
class Row:
    id: str
    document: str
    text: str
    text_hash: str = ""
    status: str = "current"  # or superseded, deprecated


def identifiers(query: str) -> list[str]:
    return list(dict.fromkeys(m.group(0) for m in IDENTIFIER.finditer(query) if len(m.group(0)) >= 4))


def window(rows: list[Row], limit: int) -> tuple[list[Row], list[Row]]:
    """The best-ranked passages worth a model's time: no exact repeats, and no one document filling the window."""
    chosen, rest, per_document, seen = [], [], {}, set()
    for row in rows:
        fits = len(chosen) < limit and per_document.get(row.document, 0) < PER_DOCUMENT and (not row.text_hash or row.text_hash not in seen)
        (chosen if fits else rest).append(row)
        if fits:
            per_document[row.document] = per_document.get(row.document, 0) + 1
            seen.add(row.text_hash)
    return chosen, rest


def order(query: str, chosen: list[Row], rest: list[Row], scores: dict[str, float] | None) -> list[Row]:
    """The model decides the order, with two exceptions: a passage that holds an identifier from the question stays in front,
    in search's own order, and an outdated one never passes a current one. No scores means that search's order stands."""
    if scores is None:
        return chosen + rest
    before = {row.id: i for i, row in enumerate(chosen)}
    exact = identifiers(query)
    ranked = sorted(chosen, key=lambda r: (-scores[r.id], before[r.id]))
    pinned = sorted((r for r in ranked if any(word in r.text for word in exact)), key=lambda r: before[r.id])
    held = [r for r in ranked if r not in pinned]
    current = [r for r in held if r.status == "current"]
    return pinned + current + [r for r in held if r.status != "current"] + rest
