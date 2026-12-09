"""Run: python backend/tests/test_repository.py"""
import io, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from openpyxl import Workbook
from app import repository as R

DC = ["deal_key", "record_id", "target_code", "scenario", "sector", "services", "country", "region", "ownership",
      "staff_band", "revenue", "adj_margin", "recurring_share", "evidence"]
PC = ["deal_key", "peer_code", "entity_id", "group", "sector", "services", "country", "region", "ownership",
      "staff_band", "evidence", "scenario"]


def book():
    wb = Workbook(); d = wb.active; d.title = "Deals"; d.append(DC)
    d.append(["alpha", "D-A", "A", "real", "building services", "install; inspection; alarm", "CA", "QC", "Not disclosed", "", 3000000, 0.11, "Not disclosed", "x"])
    d.append(["beta", "D-B", "B", "synthetic", "building services", "install; inspection", "CA", "NB", "family", "", 8000000, 0.15, 0.35, "x"])
    d.append(["gamma", "D-G", "G", "fictional", "cinema", "Not disclosed", "US", "NJ", "family", "51-200", 9450000, 0.097, "", "x"])
    p = wb.create_sheet("Peers"); p.append(PC)
    for i in range(6):
        p.append(["alpha", f"A-{i}", f"E-{i}", "closest", "building services", "install; inspection", "CA", "QC", "independent", "", "company_claim", "real"])
    p.append(["alpha", "A-9", "E-9", "consolidator", "building services", "fire and life safety", "CA", "Canada", "public", "200+", "verified_public_record", "real"])
    p.append(["beta", "B-1", "E-1", "closest", "building services", "install; inspection", "CA", "QC", "independent", "", "company_claim", "real"])
    p.append(["beta", "B-9", "E-9", "closest", "building services", "fire and life safety", "CA", "Canada", "public", "200+", "verified_public_record", "real"])
    p.append(["beta", "B-2", "E-77", "closest", "building services", "install; inspection", "CA", "NB", "family", "", "secondary_report", "real"])
    p.append(["gamma", "G-1", "F-1", "closest", "cinema", "arthouse", "US", "NJ", "family", "", "fictional_scenario", "fictional"])
    b = io.BytesIO(); wb.save(b); return b.getvalue()


def test_parse_and_records():
    b = R.parse(book())
    assert len(b["deals"]) == 3 and len(b["peers"]) == 11
    t = R.record(b["deals"][0], "target")
    assert t["services"] == {"install", "inspection", "alarm"} and t["ownership"] == set() and t["revenue"] == 3000000


def test_analysis():
    a = R.analyse(R.parse(book()))
    assert a["pairs"][0]["a"] in ("alpha", "beta") and a["pairs"][0]["b"] in ("alpha", "beta")
    assert a["pairs"][0]["basis"] == "includes synthetic or fictional"
    shared = {s["entity"]: s for s in a["shared_entities"]}
    assert set(shared) == {"E-1", "E-9"} and shared["E-9"]["consolidating"] and not shared["E-1"]["consolidating"]
    alarm = [f for f in a["position"]["alpha"]["fields"] if f["value"] == "alarm"][0]
    assert (alarm["peers_with"], alarm["peers_known"]) == (0, 7)
    assert a["position"]["gamma"]["closest_peers"], "a target with no services still gets peers"
    assert any(c["peer"] == "alpha:A-0" or c["entity"] for c in a["cross_candidates"]["beta"]) or a["cross_candidates"]["beta"] == []
    texts = " ".join(f["text"] for f in a["findings"])
    assert "consolidator or platform firm(s) appear in more than one deal" in texts
    assert all(f["label"] == "requires_verification" for f in a["findings"])
    # no finding about a service word the peers never use (vocabulary mismatch)
    assert "'alarm'" not in texts


def test_only_registered_deals_appear():
    """A deal removed from the app (not in projects.json) leaves no trace, even while the workbook keeps its rows."""
    a = R.analyse(R.parse(book()), deals=["alpha", "gamma"])
    assert [d["deal"] for d in a["deals"]] == ["alpha", "gamma"]
    assert all("beta" not in (p["a"], p["b"]) for p in a["pairs"])
    assert "beta" not in a["position"] and "beta" not in a["cross_candidates"]
    assert all("beta" not in s["deals"] for s in a["shared_entities"])  # E-1 and E-9 were shared only through beta
    assert all(not c["peer"].startswith("beta:") for cs in a["cross_candidates"].values() for c in cs)
    assert "beta" not in repr(a["findings"]).lower() and "B-1" not in repr(a) and "B-9" not in repr(a)
    assert "2 deals and 8 comparable rows" in a["notes"][1]
    # the app passes its registry; a deal that was removed is not in it
    from app import catalog
    assert "beta" not in catalog.PROJECTS and set(catalog.PROJECTS) >= {"thermostat", "intermission"}


def test_compare_needs_overlap():
    r = {"sector": "x", "services": set(), "country": set(), "region": set(), "ownership": set(), "staff_band": None,
         "revenue": None, "adj_margin": None, "recurring_share": None}
    assert R.compare(r, dict(r), {})["score"] is not None and R.compare(r, dict(r), {})["fields"] == 1
    assert not R._ok(R.compare(r, dict(r), {}))


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v(); print("ok", k)


def _alike_book():
    """Two targets that agree on everything, one that agrees on nothing."""
    from openpyxl import Workbook
    wb = Workbook(); d = wb.active; d.title = "Deals"
    d.append(["record_id", "deal_key", "target_code", "entity_id", "group", "scenario", "evidence", "sector", "services", "country",
              "region", "ownership", "staff_band", "revenue", "adj_margin", "recurring_share", "currency"])
    d.append(["a", "alpha", "A", "", "", "real", "", "fire", "install", "ca", "qc", "family", "11-50", 3000000, 0.10, 0.4, "CAD"])
    d.append(["b", "beta", "B", "", "", "real", "", "fire", "install", "ca", "qc", "family", "11-50", 3300000, 0.11, 0.4, "CAD"])
    d.append(["g", "gamma", "G", "", "", "fictional", "", "cinema", "screens", "us", "nj", "family", "200+", 9000000, 0.30, 0.9, "USD"])
    wb.create_sheet("Peers").append(["deal_key", "peer_code", "entity_id", "group", "sector", "services", "country", "region",
                                      "ownership", "staff_band", "revenue", "adj_margin", "recurring_share", "scenario", "evidence"])
    b = io.BytesIO(); wb.save(b); return b.getvalue()


def test_a_zero_similarity_pair_is_not_shown_as_a_finding():
    """Closest pair needs the same bar as the other leads: enough fields compared and a score of at least MIN_SCORE."""
    only_unlike = R.analyse(R.parse(_alike_book()), deals=["alpha", "gamma"])
    assert only_unlike["pairs"] and only_unlike["pairs"][0]["score"] < R.MIN_SCORE  # still listed in the table, with its score
    assert not any(f["text"].startswith("Closest pair") for f in only_unlike["findings"])
    like = R.analyse(R.parse(_alike_book()), deals=["alpha", "beta"])
    assert any(f["text"].startswith("Closest pair") for f in like["findings"])


def test_revenue_is_never_converted_and_only_compared_in_the_same_currency():
    cur = {"alpha": "CAD", "gamma": "USD", "beta": "CAD"}
    mixed = R.analyse(R.parse(_alike_book()), deals=["alpha", "gamma"], currencies=cur)
    pair = mixed["pairs"][0]
    assert "Revenue" not in pair["agree"] + pair["differ"] and "Revenue" in pair["left_out"]  # CAD against USD: left out
    assert "same currency" in mixed["notes"][0] and "Nothing is converted" in mixed["notes"][0]
    same = R.analyse(R.parse(_alike_book()), deals=["alpha", "beta"], currencies=cur)
    assert "Revenue" in same["pairs"][0]["agree"] + same["pairs"][0]["differ"]  # CAD against CAD: compared as it stands
    assert same["notes"][0] == "Revenue is in CAD throughout."
    assert any(d["field"] == "Revenue" and d["a"].startswith("CAD ") for d in same["pairs"][0]["detail"])  # figures name their currency


def test_every_deal_declares_its_currency_and_there_is_no_exchange_rate_file():
    import os
    from app import catalog
    assert set(catalog.CURRENCIES) == set(catalog.PROJECTS) and all(catalog.CURRENCIES.values())
    assert not hasattr(catalog, "FX") and not os.path.exists(os.path.join(os.path.dirname(R.__file__), "fx.json"))


def _look_book(many=True):
    """Alpha: 10 comparables around 4M revenue, one at 90M; the target is at 60M and 'franchise'-owned, which no peer is.
    Beta shares firm E-X with alpha (described differently) and holds a twin of A-1 under another firm id."""
    PCx = PC + ["revenue", "adj_margin"]
    wb = Workbook(); d = wb.active; d.title = "Deals"; d.append(DC)
    d.append(["alpha", "D-A", "A", "real", "building services", "install; inspection", "CA", "QC", "franchise", "51-200", 60000000, 0.12, 0.3, "x"])
    d.append(["beta", "D-B", "B", "real", "building services", "install; inspection", "CA", "NB", "family", "11-50", 5000000, 0.15, 0.35, "x"])
    p = wb.create_sheet("Peers"); p.append(PCx)
    n = 10 if many else 4
    for i in range(n):
        p.append(["alpha", f"A-{i}", f"E-{i}", "closest", "building services", "install; inspection", "CA", "QC", "independent", "11-50",
                  "company_claim", "real", 3_000_000 + i * 250_000, 0.10 + i * 0.004])
    p.append(["alpha", "A-90", "E-90", "closest", "building services", "install; inspection", "CA", "QC", "independent", "11-50", "company_claim", "real", 90_000_000, 0.11])
    p.append(["alpha", "A-X", "E-X", "closest", "building services", "install", "CA", "QC", "independent", "11-50", "company_claim", "real", 3_100_000, 0.12])
    p.append(["beta", "B-X", "E-X", "closest", "building services", "install", "CA", "QC", "public", "11-50", "company_claim", "real", 3_100_000, 0.12])
    p.append(["beta", "B-1", "E-NEW", "closest", "building services", "install; inspection", "CA", "QC", "independent", "11-50", "company_claim", "real", 3_250_000, 0.104])
    b = io.BytesIO(); wb.save(b); return b.getvalue()


def test_similarity_can_be_checked_by_hand():
    a = R.analyse(R.parse(book()))
    top = a["pairs"][0]
    assert sum(d["weight"] * d["score"] for d in top["detail"]) / sum(d["weight"] for d in top["detail"]) == pytest_approx(top["score"], 0.01)
    assert {d["field"] for d in top["detail"]} == set(top["agree"] + top["differ"]) and top["fields"] == len(top["detail"])
    m = a["method"]
    assert [f["weight"] for f in m["fields"]] == [w for _, w in R.FIELDS.values()] and m["min_score"] == R.MIN_SCORE
    assert all(f["rule"] for f in m["fields"])
    assert any(d["a"] is not None for d in top["detail"])  # values are shown, not only scores


def pytest_approx(x, tol):
    class A:
        def __eq__(s, o): return abs(o - x) <= tol
    return A()


def test_worth_a_look_screens_find_what_they_should():
    a = R.analyse(R.parse(_look_book()))
    by = {}
    for f in a["worth_a_look"]:
        by.setdefault(f["screen"], []).append(f)
    assert any("alpha: the target's revenue" in f["text"] and "above" in f["text"] for f in by["Target outside its comparables' range"])
    assert any(f["records"] == ["alpha:A-90"] for f in by["Comparable far from the others"])
    assert any("'franchise'" in f["text"] for f in by["Nothing in the peer set matches"])
    assert any(f["text"].startswith("E-X is in both") and "ownership" in f["text"] for f in by["One firm, two descriptions"])
    dup = [set(f["records"]) for f in by.get("Possible duplicate firm", [])]
    assert dup == [{"alpha:A-1", "beta:B-1"}], dup  # the twin only: neighbours on a smooth series are not duplicates
    for f in a["worth_a_look"]:
        assert f["label"] == "requires_verification" and f["evidence"] and f["support"] and f["records"]
    assert {s["screen"] for s in a["look_screens"]} >= set(by)


def test_a_screen_with_too_few_records_says_so_and_finds_nothing():
    a = R.analyse(R.parse(_look_book(many=False)))
    s = {x["screen"]: x for x in a["look_screens"]}["Target outside its comparables' range"]
    assert any("needed" in t for t in s["skipped"]) and not s["found"]
    assert not any(f["screen"] == "Target outside its comparables' range" for f in a["worth_a_look"])


def test_the_summary_model_also_reads_the_worth_a_look_leads():
    """The AI summary gets the Worth a look leads under the same residency and citation rules as the findings."""
    import asyncio, json as _j
    from app import inference as I
    seen = {}

    async def fake(c, prompt):
        seen["prompt"] = prompt
        return _j.dumps({"sentences": []})
    a = R.analyse(R.parse(_look_book()))
    cfg = {"provider": "anthropic", "model": "claude-x", "region": "northamerica-northeast1", "api_key": "x", "project": "p"}
    old_status, old_res = I.status, I.residency
    I.status = lambda c=None: {"enabled": True, "jurisdiction": "CA", "provider": "anthropic", "model": "claude-x", "region": "r", "reason": ""}
    I.residency = lambda c=None: {"alpha": {"CA"}, "beta": {"CA"}}
    from app import compliance
    old_cs = compliance.status
    compliance.status = lambda d, place, cfg=None: {"compliant": True}
    try:
        out = asyncio.run(I.summarise(a, cfg, call=fake))
    finally:
        I.status, I.residency, compliance.status = old_status, old_res, old_cs
    assert "target's revenue" in seen["prompt"] and "requires_verification" in seen["prompt"]
    assert len(out["sent"]) == len(a["findings"]) + len(a["worth_a_look"])
