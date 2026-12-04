"""Collect readings from Simple English Wikipedia (CC BY-SA 4.0).

    python -m ingest.simplewiki            # full run (~10–15 min the first time, cached after)
    python -m ingest.simplewiki --limit 5  # quick test: 5 readings per topic

Writes data/sources/simplewiki.jsonl (overwritten on each run).
"""
from __future__ import annotations

import argparse
import json
import re

from . import config as C
from .common import DATA, make_readings, polite_get, write_jsonl

OUT = DATA / "sources" / "simplewiki.jsonl"
SKIP_TITLE = re.compile(r"^(List of|Lists of|Timeline of|Index of)|\(disambiguation\)|^\d{1,4}( BC)?$", re.I)


def api(params: dict) -> dict:
    params = {**params, "format": "json", "formatversion": "2"}
    return json.loads(polite_get(C.SIMPLEWIKI_API, source="simplewiki", delay=C.SIMPLEWIKI_DELAY, params=params))


def search_titles(query: str, limit: int = 50) -> list[str]:
    data = api({"action": "query", "list": "search", "srsearch": query, "srnamespace": 0,
                "srlimit": limit, "srwhat": "text"})
    return [hit["title"] for hit in data.get("query", {}).get("search", [])]


def fetch_page(title: str) -> dict | None:
    data = api({"action": "query", "prop": "extracts|info|pageprops", "titles": title, "explaintext": 1,
                "exsectionformat": "wiki", "inprop": "url", "redirects": 1})
    pages = data.get("query", {}).get("pages", [])
    if not pages or pages[0].get("missing") or "disambiguation" in pages[0].get("pageprops", {}):
        return None
    p = pages[0]
    return {"title": p["title"], "url": p.get("fullurl") or f"https://simple.wikipedia.org/wiki/{p['title'].replace(' ', '_')}",
            "text": p.get("extract", "")}


def text_to_paragraphs(text: str) -> list[str]:
    """Plain-text extract (wiki section format) -> paragraphs, cut at References & co."""
    paras = []
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^(=+)\s*(.*?)\s*\1$", line)
        if m:
            if m.group(2).lower() in C.SIMPLEWIKI_STOP_HEADINGS:
                break
            continue                    # other headings are dropped, their text is kept
        paras.append(line)
    return paras


def attribution(title: str, url: str) -> str:
    return (f"From the Simple English Wikipedia article '{title}' ({url}), by Wikipedia contributors, "
            f"CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/). "
            f"Vocabulary highlights added by Wordwell.")


def queries_for(topic: str) -> list[str]:
    qs = list(C.SIMPLEWIKI_QUERIES[topic])
    tw = C.SIMPLEWIKI_TOPIC_WORD[topic]
    # rotate demo words so each topic gets different ones
    start = C.TOPICS.index(topic) * 3
    words = (C.DEMO_WORDS[start:] + C.DEMO_WORDS[:start])[:C.SIMPLEWIKI_WORD_QUERIES_PER_TOPIC]
    return qs + [f"{w} {tw}" for w in words]


def collect(limit_per_topic: int | None = None) -> list[dict]:
    seen_titles: set[str] = set()
    out: list[dict] = []
    for topic in C.TOPICS:
        cap = limit_per_topic or C.SIMPLEWIKI_CAP[topic]
        got = 0
        for q in queries_for(topic):
            if got >= cap:
                break
            for title in search_titles(q, limit=20):
                if got >= cap:
                    break
                if title in seen_titles or SKIP_TITLE.search(title):
                    continue
                seen_titles.add(title)
                page = fetch_page(title)
                if not page:
                    continue
                rs = make_readings(source="simplewiki", source_url=page["url"], title=page["title"],
                                   paragraphs=text_to_paragraphs(page["text"]),
                                   attribution=attribution(page["title"], page["url"]),
                                   author="Wikipedia contributors", source_category=q, topic=topic)
                if not rs:
                    continue            # too short after cleaning (many Simple Wikipedia pages are stubs)
                rs = rs[:cap - got]
                out.extend(rs)
                got += len(rs)
                print(f"  [{topic}] {page['title']}: {len(rs)} reading(s)  ({got}/{cap})")
        print(f"{topic}: {got} readings")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, help="readings per topic (default: caps in config.py)")
    args = ap.parse_args()
    readings = collect(args.limit)
    write_jsonl(readings, OUT)
    print(f"Saved {len(readings)} readings to {OUT}")


if __name__ == "__main__":
    main()
