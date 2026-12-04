from ingest.common import make_readings, split_into_parts, words


def para(n):
    return " ".join(["word"] * n) + "."


def test_split_keeps_parts_between_limits():
    parts = split_into_parts([para(120)] * 10)
    sizes = [sum(words(p) for p in g) for g in parts]
    assert all(150 <= s <= 500 for s in sizes), sizes


def test_short_tail_is_merged():
    parts = split_into_parts([para(300), para(220), para(40)])
    assert len(parts) == 2


def test_make_readings_requires_attribution_and_skips_short():
    try:
        make_readings(source="frym", source_url="", title="X", paragraphs=[para(200)], attribution="")
        assert False
    except ValueError:
        pass
    assert make_readings(source="frym", source_url="u", title="X", paragraphs=[para(50)], attribution="a") == []


def test_make_readings_shape():
    rs = make_readings(source="simplewiki", source_url="https://simple.wikipedia.org/wiki/Habit",
                       title="Habit", paragraphs=[para(200), "Photo by someone", para(200)], attribution="From …")
    assert len(rs) == 1
    r = rs[0]
    assert r["license"] == "CC BY-SA 4.0" and r["id"] == "simplewiki:habit:1"
    assert "Photo by someone" not in r["paragraphs"]


def test_clean_paragraph_removes_marks_and_fixes_spacing():
    from ingest.common import clean_paragraph
    p = "Cars are a good example ( Figure 3 ). It works properly [ 2 ]. Also [4, 5] and (see Figure 2A). New York City.The editor is here."
    assert clean_paragraph(p) == "Cars are a good example. It works properly. Also and. New York City. The editor is here."
    assert clean_paragraph("The U.S. economy grew.") == "The U.S. economy grew."


def test_long_articles_keep_three_parts():
    rs = make_readings(source="simplewiki", source_url="u", title="Science", paragraphs=[para(120)] * 40, attribution="a")
    assert len(rs) == 3 and rs[0]["title"] == "Science (part 1)" and rs[0]["parts"] > 3
