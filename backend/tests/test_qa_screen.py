"""The Questions and answers table on the Adjustable dashboard screen is literal markup, so it can drift from
backend/app/sources.py (the list behind the Excel export and the click-any-number answers). This keeps them in step."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import html
import pathlib
import re

from app import sources

SCREEN = pathlib.Path(__file__).resolve().parents[2] / "screens" / "Dashboard.dc.html"


def _rows():
    s = SCREEN.read_text(encoding="utf-8")
    i = s.index('aria-labelledby="qa-h"')
    body = s[i: s.index("</section>", i)]
    rows = []
    for tr in re.findall(r"<tr\b.*?</tr>", body, re.S)[1:]:
        rows.append([html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", tr, re.S)])
    return rows


def test_every_question_is_on_the_screen_with_the_same_answer():
    rows = {r[0]: r for r in _rows()}
    assert list(rows) == [q[0] for q in sources.QA]
    for qid, cat, question, figure, sheet, cell, why in sources.QA:
        assert rows[qid][1:] == [cat, question, figure, why, f"{sheet} · {cell}"], qid


def test_every_answer_points_at_a_tab_the_links_know():
    for qid, _cat, _q, _fig, sheet, cell, _why in sources.QA:
        assert sheet in sources.GID, (qid, sheet)
        assert re.fullmatch(r"[A-Z]+\d+(:[A-Z]+\d+)?", cell), (qid, cell)
