"""The Request tracker screens are literal markup that copies requests from the screens that own them, so they can
drift. This keeps them in step: every seller question, people question and workforce question on its own screen has
exactly one row on Requests with the same wording, and the Intermission request list matches its Documents screen.
Design: docs/REQUEST_TRACKER.md."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import html
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCREENS = ROOT / "screens"
PACK = ROOT / "projects" / "intermission" / "screens"

STATUSES = {"Draft", "Held for counsel", "Sent", "Partly answered", "Answered", "Closed", "Not disclosed", "Withdrawn", "Open"}
LABELS = {"verified_public_record", "company_claim", "management_provided_unreconciled", "requires_verification", "secondary_report",
          "not_found_in_scoped_search", "unverified_allegation", "illustrative_assumption", "fictional_scenario"}


def _read(path):
    return path.read_text(encoding="utf-8")


def _text(s):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))).strip()


def _rows(s):
    return re.findall(r"<tr\b.*?</tr>", s, re.S)


def _cells(tr):
    return [_text(c) for c in re.findall(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", tr, re.S)]


def _by_code(s, pattern):
    out = {}
    for tr in _rows(s):
        c = _cells(tr)
        if c and re.match(pattern, c[0]):
            code = re.match(pattern, c[0]).group(0)
            assert code not in out, f"{code} appears twice"
            out[code] = (c, tr)
    return out


def test_seller_questions_match_questions_to_ask():
    src = _by_code(_read(SCREENS / "Questions.dc.html"), r"SQ-\d\d")
    req = _by_code(_read(SCREENS / "Requests.dc.html"), r"SQ-\d\d")
    assert list(req) == list(src) == [f"SQ-{n:02d}" for n in range(1, 12)]
    for code, (c, tr) in src.items():
        bold = _text(re.search(r"<b>(.*?)</b>", tr, re.S).group(1))
        status = _text(re.search(r"<span[^>]*>(.*?)</span>", re.findall(r"<td\b.*?</td>", tr, re.S)[-1], re.S).group(1))
        rc, rtr = req[code]
        assert bold in rc[1], code                                       # the question is word for word
        assert c[0].replace(code, "").strip() in rc[0], code             # the issue codes are the same
        assert status in rc[-1], (code, status)                          # the status is the one Questions to ask shows
        for item in [x.strip() for x in re.split(r";", c[-2].rstrip(".").split(". Totals")[0]) if x.strip()]:
            assert item[1:] in rc[2], (code, item)                       # every item asked for is listed


def test_people_questions_match_their_screens():
    for code_pat, screen in ((r"L-\d\d", "Leadership"), (r"W-\d\d", "Workforce")):
        src = _by_code(_read(SCREENS / f"{screen}.dc.html"), code_pat)
        req = _by_code(_read(SCREENS / "Requests.dc.html"), code_pat)
        assert list(req) == list(src) and len(src) in (5, 8), screen
        for code, (c, _tr) in src.items():
            assert c[1] in req[code][0][1], code
            assert req[code][0][-1] == "Held for counsel", code


def test_every_status_is_one_of_the_eight_or_the_carried_over_open():
    for page in (SCREENS / "Requests.dc.html", PACK / "Requests.dc.html"):
        s = _read(page)
        seen = set(re.findall(r"font-family: 'IBM Plex Mono', monospace; background: #[0-9A-Fa-f]{6}; color: #[0-9A-Fa-f]{6}(?:; white-space: nowrap)?\">([^<]+)</span>", s))
        seen = {html.unescape(x) for x in seen}
        assert seen <= STATUSES | LABELS, (page.name, seen - STATUSES - LABELS)


def test_banner_counts_are_the_real_counts():
    s = _read(SCREENS / "Requests.dc.html")
    sq = _by_code(s, r"SQ-\d\d")
    n_open = sum("Open" in c[-1] for c, _ in sq.values())
    n_part = sum("Partly answered" in c[-1] for c, _ in sq.values())
    n_held = sum("Held for counsel" in c[-1] for c, _ in _by_code(s, r"(?:SQ|L|W)-\d\d").values())
    lines = len(_by_code(s, r"(?:SQ|L|W)-\d\d"))
    assert f"{lines} lines" in _text(s) and f"{n_open} are Open, {n_part} are Partly answered and {n_held} are Held for counsel" in _text(s)


def test_intermission_list_matches_its_documents_screen():
    docs = _by_code(_read(PACK / "Documents.dc.html"), r"R-\d\d")
    req = _by_code(_read(PACK / "Requests.dc.html"), r"R-\d\d")
    assert list(req) == list(docs) == [f"R-{n:02d}" for n in range(1, 14)]
    for code, (c, _tr) in docs.items():
        r = req[code][0]
        assert r[1] == c[1] and r[2] == c[2], code                  # same document, same issue
        assert r[3] == f"Before {c[3]}", code                       # the gate becomes the due point
        assert r[-1] == "Draft", code                               # nothing has been sent, as on Documents


def test_the_pack_screen_names_no_pilot_content():
    s = _text(_read(PACK / "Requests.dc.html"))
    for word in ("Thermostat", "SQ-0", "SQ-1", "CQ-", "HVAC", "Alberta", "C$"):
        assert word not in s, word


def test_pilot_screen_records_no_dates_owners_or_personal_details():
    raw = _read(SCREENS / "Requests.dc.html")
    rows = _by_code(raw, r"(?:SQ|L|W)-\d\d")
    assert len(rows) == 24
    for code, (c, _tr) in rows.items():
        assert "Not set" in c, code                                  # owner, sent and due are blank: nothing invented
    assert not re.search(r"\b20\d\d-\d\d-\d\d\b", _text(raw))
