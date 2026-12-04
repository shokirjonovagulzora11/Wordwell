"""Shared helpers for the collection scripts (Person 1, Stage 1).

Every source script (simplewiki.py, frym.py, globalvoices.py) must produce
readings with `make_readings(...)` and save them with `append_jsonl(...)`, so
data/readings.jsonl has one shape whatever the publisher.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"
READINGS_FILE = DATA / "readings.jsonl"

MIN_WORDS = 150          # skip readings shorter than this after cleaning
TARGET_MAX_WORDS = 500   # split longer articles into parts of 250–500 words
TARGET_MIN_WORDS = 250
MAX_PARTS = 3            # keep at most 3 readings per article (more variety, fewer giant articles)

LICENSES = {
    "simplewiki": "CC BY-SA 4.0",
    "frym": "CC BY 4.0",
    "globalvoices": "CC BY 3.0",
}


def words(text: str) -> int:
    return len(re.findall(r"[A-Za-z’'-]+", text))


FIGURE_REF = re.compile(r"\s*\(\s*(see\s+)?(Figures?|Fig\.|Tables?|Box)\s*[\dA-Z,\s–-]*\)", re.I)
NUMBER_REF = re.compile(r"\s*\[\s*\d+(\s*[,–-]\s*\d+)*\s*\]")


def clean_paragraph(p: str) -> str:
    p = NUMBER_REF.sub("", p)                   # [1], [ 2 ], [2, 3], [4–6] reference marks
    p = FIGURE_REF.sub("", p)                   # ( Figure 3 ), (see Figure 2A), (Table 1)
    p = re.sub(r"([a-z]{2}[.!?])([A-Z][a-z])", r"\1 \2", p)   # "City.The" -> "City. The"
    p = re.sub(r"\s+([,.;:!?])", r"\1", p)       # no space before punctuation
    p = re.sub(r"\s+", " ", p).strip()
    return p


def split_into_parts(paragraphs: list[str], max_words: int = TARGET_MAX_WORDS,
                     min_words: int = TARGET_MIN_WORDS) -> list[list[str]]:
    """Group paragraphs into parts of about min..max words, never splitting a paragraph.
    A short last part is merged into the previous one when the merged part stays under 1.2 × max."""
    parts: list[list[str]] = []
    cur: list[str] = []
    n = 0
    for p in paragraphs:
        w = words(p)
        if cur and n + w > max_words and n >= min_words:
            parts.append(cur)
            cur, n = [], 0
        cur.append(p)
        n += w
    if cur:
        prev = sum(words(x) for x in parts[-1]) if parts else 0
        if parts and n < min_words and prev + n <= max_words * 1.2:
            parts[-1].extend(cur)      # small tail: merge if the result stays readable
        else:
            parts.append(cur)
    return parts


def make_readings(*, source: str, source_url: str, title: str, paragraphs: list[str],
                  attribution: str, author: str | None = None, published: str | None = None,
                  source_category: str | None = None, topic: str | None = None,
                  max_parts: int = MAX_PARTS) -> list[dict]:
    """Clean, split and package one article as one or more readings."""
    if source not in LICENSES:
        raise ValueError(f"unknown source {source}")
    if not attribution or not source_url:
        raise ValueError("attribution and source_url are required for every reading")
    paras = [clean_paragraph(p) for p in paragraphs]
    paras = [p for p in paras if words(p) >= 8]   # drop captions, menu leftovers
    if sum(words(p) for p in paras) < MIN_WORDS:
        return []
    groups = split_into_parts(paras)
    total = len(groups)
    groups = groups[:max_parts]
    out = []
    for i, group in enumerate(groups, start=1):
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60]
        out.append({
            "id": f"{source}:{slug}:{i}",
            "source": source,
            "source_url": source_url,
            "title": title if total == 1 else f"{title} (part {i})",
            "part": i,
            "parts": total,
            "author": author,
            "published": published,
            "license": LICENSES[source],
            "attribution": attribution,
            "source_category": source_category,
            "topic": topic,                     # from the source; Stage 2 may correct it
            "paragraphs": group,
        })
    return out


def append_jsonl(readings: list[dict], path: Path = READINGS_FILE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        for r in readings:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_jsonl(readings: list[dict], path: Path) -> None:
    """Overwrite `path` with these readings (used for data/sources/<source>.jsonl)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in readings:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def load_jsonl(path: Path = READINGS_FILE) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


_last_request: dict[str, float] = {}


def polite_get(url: str, *, source: str, delay: float, params: dict | None = None) -> str:
    """GET with an on-disk cache (never download twice) and a per-source delay."""
    import requests  # imported here so the rest of this module works without it

    key = hashlib.sha1((url + json.dumps(params or {}, sort_keys=True)).encode()).hexdigest()
    cache = RAW / source / f"{key}.txt"
    if cache.exists():
        return cache.read_text(encoding="utf-8")
    wait = _last_request.get(source, 0) + delay - time.time()
    if wait > 0:
        time.sleep(wait)
    contact = os.getenv("CONTACT_EMAIL", "team@example.com")
    resp = requests.get(url, params=params, timeout=30,
                        headers={"User-Agent": f"WordwellHackathon/0.1 ({contact})"})
    _last_request[source] = time.time()
    resp.raise_for_status()
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(resp.text, encoding="utf-8")
    return resp.text
