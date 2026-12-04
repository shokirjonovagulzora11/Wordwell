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
