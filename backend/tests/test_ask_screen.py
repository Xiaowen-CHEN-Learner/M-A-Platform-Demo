"""The Ask the evidence screens are literal markup that quote the evidence registers and the design doc, so they can
drift. This keeps them in step and checks that the worked example on the Intermission screen obeys the rules it
shows: every sentence cites a fact that was sent, labels are the register's own, and no number is added.
Design: docs/ASK_THE_EVIDENCE.md."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import html
import pathlib
import re

from app import inference

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCREENS = ROOT / "screens"
PACK = ROOT / "projects" / "intermission" / "screens"
DOC = ROOT / "docs" / "ASK_THE_EVIDENCE.md"

LABELS = {"verified_public_record", "company_claim", "management_provided_unreconciled", "requires_verification", "secondary_report",
          "not_found_in_scoped_search", "unverified_allegation", "illustrative_assumption", "fictional_scenario"}
STATE_WORDS = [
    "AI is off. Ask the evidence cannot answer questions yet.",
    "This deal's data may not be processed in the model's region. Nothing was sent.",
    "Not found in the evidence register for this deal.",
    "The answer cited nothing it could show, so it was dropped.",
]


def _read(p):
    return p.read_text(encoding="utf-8")


def _text(s):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))).strip()


def _register(path):
    out = {}
    for tr in re.findall(r"<tr\b.*?</tr>", _read(path), re.S):
        c = [_text(x) for x in re.findall(r"<t[hd]\b[^>]*>(.*?)</t[hd]>", tr, re.S)]
        if len(c) == 5 and re.fullmatch(r"F-\d{4}", c[0]):
            out[c[0]] = {"claim": c[1], "entity": c[2], "label": c[3], "review": c[4]}
    return out


def _main(path):
    s = _read(path)
    return s[s.index("<main"):s.index("</main>")]


def _examples():
    """The three example blocks on the Intermission screen: question, facts sent, kept sentences, dropped sentences."""
    s = _main(PACK / "Ask.dc.html")
    blocks = re.split(r"(?=<div style=\"font: 600 11px Inter, sans-serif; color: #475467; letter-spacing: 0.06em; text-transform: uppercase\">Question \d)", s)[1:]
    out = []
    for b in blocks:
        q = _text(re.search(r"<p style=\"margin: 4px 0 12px[^>]*>(.*?)</p>", b, re.S).group(1))
        sent = re.findall(r"<td[^>]*><b>(F-\d{4})</b></td>", b)
        kept = []
        for p in re.findall(r"<p style=\"margin: 0 0 8px; font-size: 14.5px[^>]*>(.*?)</p>", b, re.S):
            chips = re.findall(r"(F-\d{4}) · ([a-z_]+)", _text(p))
            sentence = _text(re.split(r"<span", p, maxsplit=1)[0])
            kept.append((sentence, chips))
        dropped = [_text(p) for p in re.findall(r"<p style=\"margin: 0 0 4px[^>]*line-through[^>]*>(.*?)</p>", b, re.S)]
        out.append({"q": q, "sent": sent, "kept": kept, "dropped": dropped, "block": b})
    return out


def test_registers_are_counted_from_their_screens():
    thermostat, pack = _register(SCREENS / "Evidence.dc.html"), _register(PACK / "Evidence.dc.html")
    assert (len(thermostat), len(pack)) == (9, 36)
    s = _text(_main(SCREENS / "Ask.dc.html"))
    assert f"holds {len(thermostat)} facts for this deal today" in s
    for label in {r["label"] for r in thermostat.values()}:
        n = sum(r["label"] == label for r in thermostat.values())
        assert re.search(rf"{label} {n} ", s), label
    sources = len(re.findall(r"<dt[^>]*>Source</dt>", _read(SCREENS / "Evidence.dc.html")))
    assert sources == 1 and f"On {sources} of {len(thermostat)}" in s
    p = _text(_main(PACK / "Ask.dc.html"))
    assert f"The register holds {len(pack)} facts" in p
    tagged = sum(bool(re.search(r"\bS\d{1,2}\b", r["review"])) for r in pack.values())
    assert f"{tagged} of {len(pack)} rows name a source tag" in p


def test_doc_counts_match_the_registers():
    thermostat, pack = _register(SCREENS / "Evidence.dc.html"), _register(PACK / "Evidence.dc.html")
    tagged = sum(bool(re.search(r"\bS\d{1,2}\b", r["review"])) for r in pack.values())
    doc = _read(DOC)
    assert f"| Project Thermostat | {len(thermostat)} | 1 (F-0102" in doc
    assert f"| Project Intermission | {len(pack)} | {tagged} name a source tag" in doc


def test_every_example_sentence_cites_a_fact_that_was_sent_with_its_own_label():
    pack = _register(PACK / "Ask.dc.html".replace("Ask", "Evidence"))
    ex = _examples()
    assert len(ex) == 3
    for e in ex[:2]:
        assert e["kept"] and e["sent"]
        for fid in e["sent"]:
            assert fid in pack, fid
            assert pack[fid]["claim"] in _text(e["block"]), fid                      # the claim is quoted exactly
        for sentence, chips in e["kept"]:
            assert chips, sentence                                                   # no sentence without a cite
            for fid, label in chips:
                assert fid in e["sent"], (sentence, fid)                             # the cite is a fact that was sent
                assert pack[fid]["label"] == label, (fid, label)                    # the label is the register's own


def test_no_kept_sentence_adds_a_number():
    pack = _register(PACK / "Evidence.dc.html")
    for e in _examples()[:2]:
        allowed_q = inference._numbers(e["q"])
        for sentence, chips in e["kept"]:
            held = set(allowed_q)
            for fid, _ in chips:
                held |= inference._numbers(pack[fid]["claim"] + " " + pack[fid]["review"]) | {fid[2:].lstrip("0")}
            extra = sorted(n for n in inference._numbers(sentence) if n not in held)
            assert not extra, (sentence, extra)


def test_the_dropped_sentence_really_fails_the_gateways_number_rule():
    pack = _register(PACK / "Evidence.dc.html")
    e = _examples()[0]
    assert len(e["dropped"]) == 1
    facts = " ".join(pack[f]["claim"] + " " + pack[f]["review"] for f in e["sent"])
    extra = inference._numbers(e["dropped"][0]) - inference._numbers(facts) - inference._numbers(e["q"])
    assert extra, "the example of a dropped sentence must add a number that no sent fact holds"


def test_the_not_found_question_matches_nothing_in_the_register():
    pack = _register(PACK / "Evidence.dc.html")
    e = _examples()[2]
    assert e["sent"] == [] and e["kept"] == []
    corpus = " ".join(r["claim"] + " " + r["review"] for r in pack.values()).lower()
    words = [w for w in re.findall(r"[a-z]+", e["q"].lower()) if w not in {"what", "is", "abc", "s"}]
    assert words and not [w for w in words if w in corpus], words
    assert "Sent 0 facts. No model was called." in _text(e["block"])


def test_state_wording_is_the_same_in_the_doc_and_both_screens():
    doc, sp, im = _read(DOC), _text(_main(SCREENS / "Ask.dc.html")), _text(_main(PACK / "Ask.dc.html"))
    for w in STATE_WORDS:
        assert w in doc and w in sp and w in im, w


def test_rules_and_checks_match_the_doc():
    doc, sp, im = _read(DOC), _text(_main(SCREENS / "Ask.dc.html")), _text(_main(PACK / "Ask.dc.html"))
    rules = re.findall(r"^\d\. (.+)$", doc.split("## Rules")[1].split("## ")[0], re.M)
    assert len(rules) == 8
    for page in (SCREENS / "Ask.dc.html", PACK / "Ask.dc.html"):
        assert [_text(x) for x in re.findall(r"<li[^>]*>(.*?)</li>", _main(page), re.S)] == rules, page.name   # same words, same order
    checks = re.findall(r"^\| ([^|]+) \| ([^|]+) \|$", doc.split("## Checks before it goes live")[1].split("## ")[0], re.M)[2:]
    assert len(checks) == 10
    norm = lambda t: t.replace('"', "").replace("“", "").replace("”", "")
    for name, what in checks:
        for page in (sp, im):
            assert name.strip() in page and norm(what.strip()) in norm(page), (name, what)


def test_only_known_labels_appear():
    for page in (SCREENS / "Ask.dc.html", PACK / "Ask.dc.html"):
        seen = set(re.findall(r"\b[a-z]+(?:_[a-z]+)+\b", _text(_main(page))))
        assert seen <= LABELS, (page.name, seen - LABELS)


def test_pilot_screen_shows_no_answer_and_says_the_ai_is_off():
    raw = _main(SCREENS / "Ask.dc.html")
    s = _text(raw)
    assert "Nothing here calls a model" in s and "The AI feature is off" in s
    assert "line-through" not in raw and "Answer shown" not in s and "Facts sent to the model ·" not in s
    assert not re.search(r"F-\d{4} · [a-z_]+", s)                                 # no cite chip: no answer is shown


def test_the_pack_screen_names_no_pilot_content_and_says_it_is_by_hand():
    s = _text(_main(PACK / "Ask.dc.html"))
    for word in ("Thermostat", "SQ-0", "SQ-1", "CQ-", "HVAC", "Alberta", "C$"):
        assert word not in s, word
    assert "written by hand" in s and "No model was called" in s


def test_the_screens_are_linked_once_from_every_deal_screen():
    for folder, pat in ((SCREENS, r'<a href="Ask\.dc\.html"'), (PACK, r'<a href="Ask\.dc\.html"')):
        for p in folder.glob("*.dc.html"):
            s = _read(p)
            s = s[s.index("<nav"):s.index("</nav>")]  # once in the menu; a page body (How it works) may link it too
            if 'href="Requests.dc.html"' in s:
                assert len(re.findall(pat, s)) == 1, p.name
    for p in (SCREENS / "Ask.dc.html", PACK / "Ask.dc.html"):
        assert len(re.findall(r'<a href="Ask\.dc\.html" aria-current="page"', _read(p))) == 1


def test_the_dropped_example_is_wrong_in_fact_not_only_in_form():
    """The example says adding the owner loans again counts them twice. Check that against the Financials screen."""
    t = _text(_main(PACK / "Financials.dc.html"))
    parts = [int(re.search(rf"{name} \$?([\d,]+)", t).group(1).replace(",", "")) for name in
             ("Term loan \\(bank\\)", "Equipment financing", "SBA pandemic loan", "Owner loans \\(related party\\)")]
    gross = int(re.search(r"Gross debt \$?([\d,]+)", t).group(1).replace(",", ""))
    assert sum(parts) == gross == 2520000 and parts[3] == 210000
    e = _examples()[0]
    assert "already includes the $210,000 in the $2,520,000" in _text(e["block"])


def test_the_audit_line_is_described_with_fields_it_really_has():
    from app import audit
    assert set(audit.AI_FIELDS) == {"provider", "region", "refused"}
    for page in (SCREENS / "Ask.dc.html", PACK / "Ask.dc.html", DOC):
        t = _text(_main(page)) if page.suffix == ".html" else _read(page)
        assert "how many facts were sent, the provider" not in t, page.name
