"""Offline tests for the three collectors: the network is replaced by sample responses."""
import json

import pytest

from ingest import config as C
from ingest import frym, globalvoices, simplewiki

SENT = ("People often maintain a significant routine because a gentle approach helps them improve "
        "their focus and explore new ideas over many weeks. ")
LONG = SENT * 4   # ~80 words per paragraph


# ---------------------------------------------------------------- Simple Wikipedia

def fake_wiki(url, *, source, delay, params=None):
    if params.get("list") == "search":
        return json.dumps({"query": {"search": [{"title": "Habit"}, {"title": "List of habits"},
                                                {"title": "Stub page"}, {"title": "Mercury"}]}})
    title = params["titles"]
    if title == "Mercury":
        return json.dumps({"query": {"pages": [{"title": "Mercury", "pageprops": {"disambiguation": ""}}]}})
    text = "Short." if title == "Stub page" else (
        f"{LONG}\n\n== History ==\n{LONG}\n{LONG}\n\n== Related pages ==\nSome link text here.\n\n== References ==\n[1] Book.")
    return json.dumps({"query": {"pages": [{"title": title, "fullurl": f"https://simple.wikipedia.org/wiki/{title}",
                                            "extract": text}]}})


def test_simplewiki(monkeypatch):
    monkeypatch.setattr(simplewiki, "polite_get", fake_wiki)
    out = simplewiki.collect(limit_per_topic=2)
    assert out, "should collect readings"
    r = out[0]
    assert r["source"] == "simplewiki" and r["title"] == "Habit" and r["topic"] == "Psychology"
    assert "CC BY-SA 4.0" in r["attribution"] and r["source_url"].endswith("/Habit")
    text = " ".join(r["paragraphs"])
    assert "Related pages" not in text and "References" not in text and "== History ==" not in text
    titles = {x["title"] for x in out}
    assert not any("List of" in t or "Stub" in t or "Mercury" in t for t in titles)
    assert len({x["id"] for x in out}) == len(out)   # same page is never collected twice


# ---------------------------------------------------------------- Frontiers for Young Minds

FRYM_HTML = f"""<html><head>
<meta name="citation_title" content="The Amazing Thalamus: Your Brain's Message Center">
<meta name="citation_author" content="W. Martin Usrey"><meta name="citation_author" content="Sabine Kastner">
<meta name="citation_publication_date" content="2026/08/31"></head>
<body><header><p>Menu menu menu</p></header><main>
<h2>Authors and reviewers</h2><p>Sabine is a professor who studies attention and has worked on the brain for many years at a large university in the United States of America with students.</p>
<h2>Abstract</h2><p>{LONG}</p>
<h2>How Does Your Brain Make Sense of the World?</h2><p>{LONG}</p>
<figure><img src="x.png"><figcaption><p>Figure 1 - A picture of the brain with many labelled parts that explain the thalamus to readers.</p></figcaption></figure>
<p>Figure 2 - Another caption that should be removed from the text of the article for readers.</p>
<h3>Job #1: The Messenger of the Senses</h3><p>{LONG}</p><p>{LONG}</p>
<h2>Glossary</h2><p>Thalamus: a part of the brain that sends messages from the senses to other parts of the brain.</p>
<h2>Conflict of Interest</h2><p>The authors declare that the research was conducted in the absence of any commercial relationships.</p>
<h2>References</h2><ul><li>Usrey 2020.</li></ul></main><footer><p>Copyright notice</p></footer></body></html>"""


def fake_frym(url, *, source, delay, params=None):
    if "/articles/10.3389/" in url:
        return FRYM_HTML
    return '<a href="/articles/10.3389/frym.2026.1669558">x</a><a href="/articles/10.3389/frym.2026.1669558">dup</a>'


def test_frym_extract():
    a = frym.extract_article(FRYM_HTML, "https://kids.frontiersin.org/articles/10.3389/frym.2026.1669558")
    text = " ".join(a["paragraphs"])
    assert a["title"].startswith("The Amazing Thalamus") and a["authors"] == ["W. Martin Usrey", "Sabine Kastner"]
    assert a["year"] == "2026" and a["doi"] == "10.3389/frym.2026.1669558"
    assert "professor" not in text and "Figure" not in text and "Thalamus:" not in text
    assert "commercial relationships" not in text and "Menu" not in text
    assert len(a["paragraphs"]) == 4


def test_frym_collect(monkeypatch):
    monkeypatch.setattr(frym, "polite_get", fake_frym)
    out = frym.collect(limit=1)
    assert out and all(r["source"] == "frym" for r in out)
    assert "CC BY 4.0" in out[0]["attribution"] and "Usrey and Sabine Kastner" in out[0]["attribution"]
    assert len({r["source_url"] for r in out}) >= 1


# ---------------------------------------------------------------- Global Voices

def rss(items):
    body = "".join(f"""<item><title>{t}</title><link>{l}</link><dc:creator><![CDATA[Ana Author]]></dc:creator>
<pubDate>Tue, 10 Mar 2026 08:00:00 +0000</pubDate><content:encoded><![CDATA[{c}]]></content:encoded></item>"""
                   for t, l, c in items)
    return f"""<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"
xmlns:dc="http://purl.org/dc/elements/1.1/"><channel><title>GV</title>{body}</channel></rss>"""


FULL = (f"<figure><img src='a.jpg'><figcaption>Photo by someone famous standing in a street.</figcaption></figure>"
        f"<p>{LONG}</p><blockquote class='twitter-tweet'><p>{LONG}</p></blockquote><p>Read more: another story</p>"
        f"<p>{LONG}</p><p>The post X appeared first on Global Voices.</p>")


def fake_gv(url, *, source, delay, params=None):
    if "/feed/" in url:
        if "paged" in url:
            return rss([])
        return rss([("Full story", "https://globalvoices.org/2026/03/10/full/", FULL),
                    ("Short feed story", "https://globalvoices.org/2026/03/10/short/", "<p>Only a teaser.</p>")])
    return f"<html><body><div class='entry-container'><div class='entry'><p>{LONG}</p><p>{LONG}</p></div></div></body></html>"


def test_globalvoices(monkeypatch):
    monkeypatch.setattr(globalvoices, "polite_get", fake_gv)
    monkeypatch.setattr(C, "GV_TOPICS", {"health": "Health"})
    out = globalvoices.collect(limit=5)
    assert len(out) == 2
    full = next(r for r in out if r["title"] == "Full story")
    text = " ".join(full["paragraphs"])
    assert "Photo" not in text and "Read more" not in text and "appeared first" not in text
    assert len(full["paragraphs"]) == 2               # the embedded tweet is gone
    assert full["attribution"].startswith("This story by Ana Author originally appeared on Global Voices on March 10, 2026")
    assert full["published"] == "2026-03-10" and full["topic"] == "Health"
    short = next(r for r in out if r["title"] == "Short feed story")   # text fetched from the page
    assert len(short["paragraphs"]) == 2


def test_run_all_report(tmp_path, monkeypatch):
    from ingest import run_all
    rs = simplewiki.make_readings(source="simplewiki", source_url="u", title="Habit",
                                  paragraphs=[LONG, LONG, LONG], attribution="a", topic="Psychology")
    rep = run_all.report(rs)
    assert "| maintain |" in rep and "Total readings: **1**" in rep


def test_frym_authors_from_copyright_line():
    html = FRYM_HTML.replace('<meta name="citation_author" content="W. Martin Usrey"><meta name="citation_author" content="Sabine Kastner">', "")
    html = html.replace("<footer><p>Copyright notice</p></footer>", "<footer><p>Copyright © 2026 Usrey and Kastner.</p></footer>")
    a = frym.extract_article(html, "https://kids.frontiersin.org/articles/10.3389/frym.2026.1669558")
    assert a["authors"] == ["Usrey", "Kastner"]
    assert "by Usrey and Kastner" in frym.attribution(a, "u")


def test_frym_authors_from_json_ld():
    html = FRYM_HTML.replace('<meta name="citation_author" content="W. Martin Usrey"><meta name="citation_author" content="Sabine Kastner">',
                             '<script type="application/ld+json">{"author": [{"name": "Ana Lee"}, {"name": "Bo Kim"}]}</script>')
    assert frym.extract_article(html, "u/articles/10.3389/frym.2026.1")["authors"] == ["Ana Lee", "Bo Kim"]
