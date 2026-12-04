"""Collect readings from Global Voices (CC BY 3.0). Text only: photos, video and embeds are removed
because media from other creators is not covered by the same license.

    python -m ingest.globalvoices             # full run (~40 stories)
    python -m ingest.globalvoices --limit 2   # quick test

Reads each topic RSS feed. Uses the full text in the feed when it is there; otherwise
downloads the story page once. Writes data/sources/globalvoices.jsonl (overwritten each run).

Attribution policy: the app must show the attribution line AT THE TOP of a Global Voices reading.
"""
from __future__ import annotations

import argparse
import re
from datetime import datetime
from email.utils import parsedate_to_datetime

from bs4 import BeautifulSoup
from lxml import etree

from . import config as C
from .common import DATA, make_readings, polite_get, words, write_jsonl

OUT = DATA / "sources" / "globalvoices.jsonl"
NS = {"content": "http://purl.org/rss/1.0/modules/content/", "dc": "http://purl.org/dc/elements/1.1/"}
DROP_PARA = re.compile(r"^(Read more|Read also|See also|This (story|post|article) is part of|Photo|Image|"
                       r"Screenshot|Featured image|Video|Note:|Update:)", re.I)


def parse_feed(xml: str) -> list[dict]:
    root = etree.fromstring(xml.encode("utf-8"), parser=etree.XMLParser(recover=True))
    items = []
    for it in root.iter("item"):
        def t(path):
            el = it.find(path, NS)
            return (el.text or "").strip() if el is not None and el.text else ""
        items.append({"title": t("title"), "link": t("link"), "author": t("dc:creator"),
                      "pub_date": t("pubDate"), "content": t("content:encoded"), "summary": t("description")})
    return items


def html_to_paragraphs(html: str) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    for bad in soup(["script", "style", "figure", "figcaption", "img", "iframe", "video", "audio", "embed",
                     "object", "noscript", "aside", "form"]):
        bad.decompose()
    for bq in soup.find_all("blockquote"):
        cls = " ".join(bq.get("class") or [])
        if any(k in cls for k in ("twitter", "instagram", "tiktok", "facebook", "embed")):
            bq.decompose()
    paras = []
    for p in soup.find_all("p"):
        if p.find_parent(["figure", "li", "table"]):
            continue
        text = re.sub(r"\s+", " ", p.get_text(" ", strip=True)).strip()
        if not text or DROP_PARA.match(text) or "appeared first on Global Voices" in text:
            continue
        if p.find_parent("div", class_=re.compile(r"wp-caption|caption")):
            continue
        paras.append(text)
    return paras


def page_paragraphs(url: str) -> list[str]:
    html = polite_get(url, source="globalvoices", delay=C.GV_DELAY)
    soup = BeautifulSoup(html, "lxml")
    body = (soup.select_one(".entry-container .entry") or soup.select_one(".entry") or soup.find("article")
            or soup.find("main"))
    return html_to_paragraphs(str(body)) if body else []


def pretty_date(pub_date: str) -> tuple[str | None, str | None]:
    """RFC 822 date from RSS -> ('2026-03-10', 'March 10, 2026')."""
    try:
        d: datetime = parsedate_to_datetime(pub_date)
        return d.strftime("%Y-%m-%d"), f"{d.strftime('%B')} {d.day}, {d.year}"
    except Exception:
        return None, None


def attribution(title: str, author: str, nice_date: str | None, url: str) -> str:
    when = f" on {nice_date}" if nice_date else ""
    return (f"This story by {author or 'Global Voices'} originally appeared on Global Voices{when} ({url}), "
            f"CC BY 3.0 (https://creativecommons.org/licenses/by/3.0/). "
            f"Changes: images and media removed, split into parts, vocabulary highlighted by Wordwell.")


def collect(limit: int | None = None) -> list[dict]:
    out: list[dict] = []
    seen: set[str] = set()
    for slug, topic in C.GV_TOPICS.items():
        want = limit or C.GV_PER_TOPIC
        got = 0
        for page in range(1, C.GV_FEED_PAGES + 1):
            if got >= want:
                break
            url = C.GV_FEED.format(slug=slug) + (f"?paged={page}" if page > 1 else "")
            try:
                items = parse_feed(polite_get(url, source="globalvoices", delay=C.GV_DELAY))
            except Exception as e:
                print(f"  ! feed {url}: {e}")
                break
            if not items:
                break
            for it in items:
                if got >= want:
                    break
                if not it["link"] or it["link"] in seen:
                    continue
                seen.add(it["link"])
                paras = html_to_paragraphs(it["content"]) if it["content"] else []
                if sum(words(p) for p in paras) < 150:
                    try:
                        paras = page_paragraphs(it["link"])
                    except Exception as e:
                        print(f"  ! {it['link']}: {e}")
                        continue
                iso_date, nice = pretty_date(it["pub_date"])
                rs = make_readings(source="globalvoices", source_url=it["link"], title=it["title"],
                                   paragraphs=paras, attribution=attribution(it["title"], it["author"], nice, it["link"]),
                                   author=it["author"] or None, published=iso_date, source_category=slug, topic=topic)
                if not rs:
                    continue
                out.extend(rs)
                got += 1
                print(f"  [{slug}] {it['title']}: {len(rs)} reading(s)")
        print(f"{slug}: {got} stories")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, help="stories per topic feed (default: config.py)")
    args = ap.parse_args()
    readings = collect(args.limit)
    write_jsonl(readings, OUT)
    print(f"Saved {len(readings)} readings to {OUT}")


if __name__ == "__main__":
    main()
