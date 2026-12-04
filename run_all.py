"""Collect everything, merge, and report.

    python -m ingest.run_all                 # all three sources, full size (~20–30 min first time)
    python -m ingest.run_all --quick         # small test run (~2 min)
    python -m ingest.run_all --only simplewiki frym
    python -m ingest.run_all --merge-only    # just rebuild readings.jsonl + report from data/sources/

Outputs:
    data/readings.jsonl         all readings, one per line (input for Stage 2)
    data/collection_report.md   counts per source/topic + demo-word coverage
    data/spot_check.txt         10 random readings to check by eye
Downloads are cached in data/raw/, so running again is fast and does not re-download.
"""
from __future__ import annotations

import argparse
import random
import re
from collections import Counter, defaultdict

from . import config as C
from .common import DATA, READINGS_FILE, load_jsonl, words, write_jsonl

SOURCES = ["simplewiki", "frym", "globalvoices"]


def word_regex(lemma: str) -> re.Pattern:
    stem = lemma[:-1] if lemma.endswith("e") else lemma
    return re.compile(rf"\b({re.escape(lemma)}|{re.escape(stem)}(?:s|es|ed|d|ing))\b", re.I)


def merge() -> list[dict]:
    merged, seen = [], set()
    for src in SOURCES:
        for r in load_jsonl(DATA / "sources" / f"{src}.jsonl"):
            if r["id"] in seen:
                continue
            seen.add(r["id"])
            merged.append(r)
    write_jsonl(merged, READINGS_FILE)
    return merged


def report(readings: list[dict]) -> str:
    lines = ["# Collection report", "", f"Total readings: **{len(readings)}**", ""]
    by = Counter((r["source"], r.get("topic") or "unassigned") for r in readings)
    topics = C.TOPICS + ["unassigned"]
    lines += ["| Source | " + " | ".join(topics) + " | Total |", "|---" * (len(topics) + 2) + "|"]
    for s in SOURCES:
        row = [by[(s, t)] for t in topics]
        lines.append(f"| {s} | " + " | ".join(map(str, row)) + f" | {sum(row)} |")
    wc = [sum(words(p) for p in r["paragraphs"]) for r in readings] or [0]
    lines += ["", f"Words per reading: min {min(wc)}, median {sorted(wc)[len(wc)//2]}, max {max(wc)}", ""]

    lines += ["## Demo word coverage", "",
              "Readings that contain the word **at least twice** (any form), by topic. "
              "Aim for 6+ readings in 2+ topics per word; under 3 means the word needs supplementary practice.", "",
              "| Word | Total | " + " | ".join(C.TOPICS) + " | OK? |", "|---" * (len(C.TOPICS) + 3) + "|"]
    for w in C.DEMO_WORDS:
        pat = word_regex(w)
        per = defaultdict(int)
        for r in readings:
            if len(pat.findall(" ".join(r["paragraphs"]))) >= 2:
                per[r.get("topic") or "unassigned"] += 1
        total = sum(per.values())
        topics_ok = sum(1 for t in C.TOPICS if per[t] >= 1)
        ok = "yes" if total >= 6 and topics_ok >= 2 else ("weak" if total >= 3 else "NO")
        lines.append(f"| {w} | {total} | " + " | ".join(str(per[t]) for t in C.TOPICS) + f" | {ok} |")
    return "\n".join(lines) + "\n"


def spot_check(readings: list[dict], n: int = 10) -> str:
    rnd = random.Random(42)
    sample = rnd.sample(readings, min(n, len(readings)))
    out = []
    for r in sample:
        text = " ".join(r["paragraphs"])
        out.append(f"=== {r['id']} [{r['source']} / {r.get('topic')}] ===\n{r['title']}\n"
                   f"{r['attribution']}\n\n{text[:700]}…\n")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="+", choices=SOURCES)
    ap.add_argument("--quick", action="store_true", help="small test run")
    ap.add_argument("--merge-only", action="store_true")
    args = ap.parse_args()

    if not args.merge_only:
        from . import frym, globalvoices, simplewiki
        runners = {"simplewiki": (simplewiki, 4), "frym": (frym, 1), "globalvoices": (globalvoices, 1)}
        for src in args.only or SOURCES:
            mod, quick_limit = runners[src]
            print(f"\n##### {src} #####")
            try:
                readings = mod.collect(quick_limit if args.quick else None)
            except Exception as e:      # one source failing must not lose the others
                print(f"!!! {src} failed: {e}")
                continue
            write_jsonl(readings, mod.OUT)
            print(f"{src}: saved {len(readings)} readings")

    readings = merge()
    (DATA / "collection_report.md").write_text(report(readings), encoding="utf-8")
    (DATA / "spot_check.txt").write_text(spot_check(readings), encoding="utf-8")
    print(f"\nMerged {len(readings)} readings into {READINGS_FILE}")
    print(f"Report: {DATA / 'collection_report.md'}   Spot check: {DATA / 'spot_check.txt'}")


if __name__ == "__main__":
    main()
