"""Collect readings from Frontiers for Young Minds (CC BY 4.0). Text only, no figures.

    python -m ingest.frym             # full run (~40 articles, a few minutes the first time)
    python -m ingest.frym --limit 3   # quick test

Finds article links on each section's "View all articles" page, adds the known seed URLs,
extracts the article body from Abstract up to Glossary / Conflict of Interest / References,
and splits each article into readings of 250–500 words.
Writes data/sources/frym.jsonl (overwritten on each run).
"""
from __future__ import annotations

import argparse
import json
import re

from bs4 import BeautifulSoup

from . import config as C
from .common import DATA, make_readings, polite_get, words, write_jsonl

OUT = DATA / "sources" / "frym.jsonl"
ARTICLE_LINK = re.compile(r"/articles/(10\.3389/frym\.\d{4}\.\d+)")
SKIP_PARA = re.compile(r"^(Figure|Fig\.|Table)\s*\d+", re.I)


def section_links(slug: str) -> list[str]:
    html = polite_get(f"{C.FRYM_BASE}/articles/{slug}", source="frym", delay=C.FRYM_DELAY)
    dois = []
    for doi in ARTICLE_LINK.findall(html):
        if doi not in dois:
            dois.append(doi)
    return [f"{C.FRYM_BASE}/articles/{d}" for d in dois]


def meta(soup: BeautifulSoup, *names: str) -> list[str]:
    vals = []
    for n in names:
        for tag in soup.find_all("meta", attrs={"name": n}) + soup.find_all("meta", attrs={"property": n}):
            v = (tag.get("content") or "").strip()
            if v and v not in vals:
                vals.append(v)
    return vals


NOT_A_NAME = re.compile(r"\b(authors?|reviewers?|young|university|institute|department|school|college|"
                        r"professor|mentor|editor|hospital|center|centre|laboratory|lab|is|was|and|the|of)\b", re.I)


def looks_like_name(text: str) -> bool:
    text = text.strip().strip(",;*†‡")
    parts = text.split()
    return (2 <= len(parts) <= 6 and len(text) <= 60 and not re.search(r"\d|@|[:!?]", text)
            and text[0].isupper() and not NOT_A_NAME.search(text))


def authors_from_box(soup: BeautifulSoup) -> list[str]:
    """Frontiers for Young Minds pages: <div class="article-authors-container"><h2>Authors</h2> ..."""
    names: list[str] = []
    for box in soup.select("[class*=article-authors]"):
        candidates = box.select("[class*=name]") or box.find_all(["h3", "h4", "h5", "strong", "b", "a"])
        for el in candidates:
            text = re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip().strip(",;*†‡")
            if looks_like_name(text) and text not in names:
                names.append(text)
    return names


def find_authors(soup: BeautifulSoup) -> list[str]:
    """Author names: the page's Authors box, citation meta tags, other meta, then JSON-LD."""
    authors = authors_from_box(soup)
    if authors:
        return authors
    authors = meta(soup, "citation_author", "dc.creator", "DC.creator", "DC.Creator", "author",
                   "article:author", "parsely-author")
    if authors:
        return authors
    for tag in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            data = json.loads(tag.string or "")
        except Exception:
            continue
        for obj in data if isinstance(data, list) else [data]:
            found = obj.get("author") if isinstance(obj, dict) else None
            for a in found if isinstance(found, list) else ([found] if found else []):
                name = a.get("name") if isinstance(a, dict) else a
                if isinstance(name, str) and name.strip() and name.strip() not in authors:
                    authors.append(name.strip())
    return authors


def heading_text(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip().rstrip(":").lower()


def extract_article(html: str, url: str) -> dict | None:
    soup = BeautifulSoup(html, "lxml")
    authors = find_authors(soup)                # before scripts/footer are removed
    if not authors:                             # last resort: "Copyright © 2026 Usrey and Kastner."
        m = re.search(r"Copyright\s*©\s*\d{4}\s+([^.\n]{2,120}?)\.", soup.get_text(" "))
        if m:
            authors = [a.strip() for a in re.split(r",\s*|\s+and\s+", m.group(1)) if a.strip()]
    for bad in soup(["script", "style", "noscript", "figure", "figcaption", "nav", "footer", "header", "aside"]):
        bad.decompose()

    title = (meta(soup, "citation_title", "og:title") or [None])[0]
    if not title and soup.h1:
        title = soup.h1.get_text(" ", strip=True)
    date = (meta(soup, "citation_publication_date", "citation_online_date", "citation_date") or [None])[0]
    m = re.search(r"\b(19|20)\d{2}\b", date or "")
    year = m.group(0) if m else (re.search(r"frym\.(\d{4})", url).group(1) if re.search(r"frym\.(\d{4})", url) else None)
    doi = ARTICLE_LINK.search(url).group(1) if ARTICLE_LINK.search(url) else None

    root = soup.find("main") or soup.find("article") or soup.body or soup
    paras: list[str] = []
    started = False
    elements = root.find_all(["h1", "h2", "h3", "h4", "h5", "p"])
    has_abstract = any(el.name != "p" and heading_text(el) == "abstract" for el in elements)
    for el in elements:
        if el.name != "p":
            h = heading_text(el)
            if h == "abstract":
                started = True
            elif started and h in C.FRYM_STOP_HEADINGS:
                break
            continue
        if el.find_parent(["li", "table", "figure", "blockquote"]):
            continue
        text = re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip()
        if not started:
            if has_abstract:
                continue                # author bios etc. before the Abstract heading
            # page without an "Abstract" heading: start at the first real paragraph
            if words(text) >= 25 and not re.search(r"(young reviewers?|university|institute|professor)", text, re.I):
                started = True
            else:
                continue
        if SKIP_PARA.match(text) or text.lower().startswith(("copyright", "citation:", "this is an open-access")):
            continue
        paras.append(text)

    if not title or sum(words(p) for p in paras) < 150:
        return None
    return {"title": title, "authors": authors, "year": year, "doi": doi, "paragraphs": paras}


def author_line(authors: list[str]) -> str:
    if not authors:
        return "the authors"
    if len(authors) <= 3:
        return ", ".join(authors[:-1]) + (" and " if len(authors) > 1 else "") + authors[-1]
    return f"{authors[0]} et al."


def attribution(a: dict, url: str) -> str:
    doi = f", doi:{a['doi']}" if a["doi"] else ""
    year = f" ({a['year']})" if a["year"] else ""
    return (f"'{a['title']}' by {author_line(a['authors'])}, originally published in Frontiers for Young Minds"
            f"{year}{doi} ({url}), CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). "
            f"Text only; split into parts and vocabulary highlighted by Wordwell.")


def plan_urls(limit: int | None) -> list[tuple[str, str]]:
    """(url, topic) pairs: section pages first, then seeds, no duplicates."""
    picked: list[tuple[str, str]] = []
    seen: set[str] = set()
    for slug, topic in C.FRYM_SECTIONS.items():
        want = limit or C.FRYM_PER_SECTION[slug]
        try:
            links = section_links(slug)
        except Exception as e:          # a section page that fails should not stop the run
            print(f"  ! could not read section {slug}: {e}")
            links = []
        n = 0
        for u in links + C.FRYM_SEED_URLS.get(topic, []):
            if n >= want:
                break
            if u not in seen:
                seen.add(u)
                picked.append((u, topic))
                n += 1
    max_total = limit * len(C.FRYM_SECTIONS) if limit else C.FRYM_MAX_ARTICLES
    return picked[:max_total]


def collect(limit: int | None = None) -> list[dict]:
    out: list[dict] = []
    for url, topic in plan_urls(limit):
        try:
            html = polite_get(url, source="frym", delay=C.FRYM_DELAY)
        except Exception as e:
            print(f"  ! {url}: {e}")
            continue
        a = extract_article(html, url)
        if not a:
            print(f"  - skipped (no article text found): {url}")
            continue
        rs = make_readings(source="frym", source_url=url, title=a["title"], paragraphs=a["paragraphs"],
                           attribution=attribution(a, url), author=author_line(a["authors"]),
                           published=a["year"], source_category=topic, topic=topic)
        out.extend(rs)
        print(f"  [{topic}] {a['title']}: {len(rs)} reading(s)")
    return out


def check_authors():
    """Print the authors found in every saved article page (no downloading)."""
    from .common import RAW
    n_ok = n_all = 0
    for f in sorted((RAW / "frym").glob("*.txt")):
        html = f.read_text(encoding="utf-8")
        if "article-authors" not in html and "citation_title" not in html:
            continue                            # a section page, not an article
        soup = BeautifulSoup(html, "lxml")
        title = (meta(soup, "citation_title", "og:title") or [f.stem])[0][:50]
        a = extract_article(html, "https://kids.frontiersin.org/articles/10.3389/frym.2026.0")
        names = a["authors"] if a else []
        n_all += 1
        n_ok += bool(names)
        print(f"{'OK ' if names else '-- '} {title:<50} | {', '.join(names) or 'NO AUTHORS FOUND'}")
    print(f"\nAuthors found for {n_ok} of {n_all} articles")


def crossref_meta(doi):
    """Authors, title and year from Crossref (free public DOI registry)."""
    import os
    try:
        raw = polite_get("https://api.crossref.org/works/" + doi, source="crossref", delay=1.0,
                         params={"mailto": os.getenv("CONTACT_EMAIL", "team@example.com")})
        msg = json.loads(raw)["message"]
    except Exception as e:
        print(f"  ! Crossref lookup failed for {doi}: {e}")
        return {}
    authors = [" ".join(x for x in (a.get("given"), a.get("family")) if x) for a in msg.get("author", [])]
    parts = (msg.get("issued") or {}).get("date-parts") or [[None]]
    return {"authors": [a for a in authors if a], "title": (msg.get("title") or [None])[0],
            "year": str(parts[0][0]) if parts[0][0] else None}


_extract_from_page = extract_article


def extract_article(html, url):
    a = _extract_from_page(html, url)
    if a and a.get("doi"):
        cr = crossref_meta(a["doi"])
        a["authors"] = cr.get("authors") or a["authors"]
        if cr.get("title"):
            a["title"] = cr["title"]
        a["year"] = cr.get("year") or a["year"]
    return a


def check_authors():
    n_ok = n_all = 0
    for url, _topic in plan_urls(None):
        a = extract_article(polite_get(url, source="frym", delay=C.FRYM_DELAY), url)
        if not a:
            continue
        n_all += 1
        n_ok += bool(a["authors"])
        print(("OK  " if a["authors"] else "--  ") + a["title"][:50].ljust(50) + " | " + (", ".join(a["authors"]) or "NO AUTHORS FOUND"))
    print(f"\nAuthors found for {n_ok} of {n_all} articles")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, help="articles per section (default: config.py)")
    ap.add_argument("--check-authors", action="store_true", help="only print authors from saved pages")
    args = ap.parse_args()
    if args.check_authors:
        check_authors()
        return
    readings = collect(args.limit)
    write_jsonl(readings, OUT)
    print(f"Saved {len(readings)} readings to {OUT}")


if __name__ == "__main__":
    main()
