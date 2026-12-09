"""Deal repository: compare every target with past targets and with its own comparables, the same way.

Reads the repository workbook (MNA_Data_DealRepository_*, a Google Sheet on the Drive with a Deals tab and a Peers
tab). Targets and peers share one record shape, so a target can be set against past targets, against its own peer
set, and against other deals' peers. Everything here is deterministic and explainable: a similarity score lists
the fields that agree and differ, and each finding names the records it rests on and how many there are.

Findings are leads, not conclusions: each carries `requires_verification` and says whether it rests only on real
records or also on synthetic or fictional ones. With few deals they are observations, not patterns.
"""
from __future__ import annotations

import io
import math
from collections import Counter, defaultdict

from openpyxl import load_workbook

MISSING = {"", "not disclosed", "undisclosed", "n/a", "none", "-", "—", "not confirmed"}
BANDS = {"<10": 0, "11-50": 1, "51-200": 2, "200+": 3}
# field -> (kind, weight). Kinds: cat = exact match; set = overlap of semicolon tags; num = closeness on a scale.
FIELDS = {
    "sector": ("cat", 3.0), "services": ("set", 2.0), "country": ("set", 1.0), "region": ("set", 1.0),
    "ownership": ("set", 1.0), "staff_band": ("band", 1.0), "revenue": ("log", 1.5), "adj_margin": ("num", 1.0),
    "recurring_share": ("num", 1.0),
}
LABELS = {"sector": "Sector", "services": "Services", "country": "Country", "region": "Region", "ownership": "Ownership",
          "staff_band": "Staff band", "revenue": "Revenue", "adj_margin": "Adjusted EBITDA margin",
          "recurring_share": "Recurring revenue share"}
CONSOLIDATING = {"platform", "public", "pe-backed", "employee-owned"}
MIN_SCORE = 0.6  # the bar for calling two records alike: a lead is shown only at or above it, for peers and for target pairs
SAME_CURRENCY = "Revenue is compared only between records in the same currency. Nothing is converted: each deal is shown in the currency it declares (backend/app/projects.json)."


def _blank(v) -> bool:
    return v is None or (isinstance(v, str) and v.strip().lower() in MISSING)


def _tags(v) -> set:
    if _blank(v):
        return set()
    return {t.strip().lower() for t in str(v).replace(",", ";").split(";") if t.strip() and t.strip().lower() not in MISSING}


def _num(v):
    if _blank(v) or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "").replace("$", "").replace("%", ""))
    except ValueError:
        return None


def parse(data: bytes) -> dict:
    """{'deals': [...], 'peers': [...]} from the repository workbook. Header row = field names."""
    wb = load_workbook(io.BytesIO(data), data_only=True, read_only=True)
    out = {}
    for tab in ("Deals", "Peers"):
        if tab not in wb.sheetnames:
            out[tab.lower()] = []
            continue
        rows = list(wb[tab].iter_rows(values_only=True))
        head = [str(h).strip() if h is not None else "" for h in rows[0]] if rows else []
        out[tab.lower()] = [dict(zip(head, r)) for r in rows[1:] if r and any(c not in (None, "") for c in r)]
    return out


def record(row: dict, role: str) -> dict:
    """One comparable shape for targets and peers."""
    rid = row.get("record_id") if role == "target" else f"{row.get('deal_key')}:{row.get('peer_code')}"
    return {
        "id": str(rid), "role": role, "deal": str(row.get("deal_key") or "").lower(),
        "code": str(row.get("target_code") if role == "target" else row.get("peer_code") or ""),
        "entity": str(row.get("entity_id") or ""), "group": str(row.get("group") or ("target" if role == "target" else "")),
        "scenario": str(row.get("scenario") or "real").lower(), "evidence": str(row.get("evidence") or ""),
        "sector": "" if _blank(row.get("sector")) else str(row["sector"]).strip().lower(),
        "services": _tags(row.get("services")), "country": _tags(row.get("country")),
        "region": _tags(row.get("region")), "ownership": _tags(row.get("ownership")),
        "staff_band": BANDS.get(str(row.get("staff_band") or "").strip()),
        "revenue": _num(row.get("revenue")), "adj_margin": _num(row.get("adj_margin")),
        "recurring_share": _num(row.get("recurring_share")), "role_note": str(row.get("role") or ""),
        "currency": str(row.get("currency") or ""),
    }


def _ranges(records: list) -> dict:
    """The widest gap on each field, used to scale closeness. Revenue gets one span per currency ("revenue:CAD"), because
    nothing is converted and so revenue in two currencies is never on one scale."""
    r = {}
    for f, (kind, _) in FIELDS.items():
        if f == "revenue":
            for code in {x["currency"] for x in records}:
                vals = [math.log10(x[f]) for x in records if x[f] and x[f] > 0 and x["currency"] == code]
                r[f"revenue:{code}"] = (max(vals) - min(vals)) if len(vals) > 1 else 0.0
            continue
        vals = [x[f] for x in records if x[f] is not None and kind in ("num", "log", "band")]
        r[f] = (max(vals) - min(vals)) if len(vals) > 1 else 0.0
    return r


def _show(f: str, r: dict):
    """A field's value as a short string for the screen, or None when the record does not hold it."""
    v, kind = r[f], FIELDS[f][0]
    if kind == "set":
        return "; ".join(sorted(v)) if v else None
    if kind == "cat":
        return v or None
    if v is None:
        return None
    if kind == "band":
        return {i: b for b, i in BANDS.items()}.get(v)
    return (f"{r['currency']} {v:,.0f}".strip()) if f == "revenue" else f"{v:g}"


def compare(a: dict, b: dict, ranges: dict) -> dict:
    """Gower-style similarity on the fields both records hold. Returns score 0..1, fields compared, which agree, and
    `detail`: every field's weight, score and the two values, so the score can be checked by hand. `left_out` names the
    fields one record does not hold (they do not count for or against)."""
    num = den = 0.0
    agree, differ, detail, left_out = [], [], [], []
    n = 0
    for f, (kind, w) in FIELDS.items():
        x, y = a[f], b[f]
        if kind in ("set",):
            if not x or not y:
                left_out.append(LABELS[f])
                continue
            s = len(x & y) / len(x | y)
        elif kind == "cat":
            if not x or not y:
                left_out.append(LABELS[f])
                continue
            s = 1.0 if x == y else 0.0
        else:
            if x is None or y is None:
                left_out.append(LABELS[f])
                continue
            key = f
            if kind == "log":
                if x <= 0 or y <= 0 or (a["currency"] and b["currency"] and a["currency"] != b["currency"]):
                    left_out.append(LABELS[f])  # not compared across currencies: nothing is converted
                    continue
                x, y = math.log10(x), math.log10(y)
                key = f"revenue:{a['currency']}"
            span = ranges.get(key) or (3.0 if kind == "band" else 1.0)
            s = max(0.0, 1.0 - abs(x - y) / span)
        num += w * s
        den += w
        n += 1
        (agree if s >= 0.5 else differ).append(LABELS[f])
        detail.append({"field": LABELS[f], "weight": w, "score": round(s, 2), "a": _show(f, a), "b": _show(f, b)})
    return {"score": round(num / den, 3) if den else None, "fields": n, "agree": agree, "differ": differ,
            "detail": detail, "left_out": left_out}


RULES = {"cat": "1 if the two are the same, otherwise 0", "set": "tags both list ÷ all tags either lists",
         "band": "1 − gap between bands ÷ widest gap in the repository", "log": "1 − gap in log10 revenue ÷ widest gap in the repository",
         "num": "1 − gap ÷ widest gap in the repository"}


def method() -> dict:
    """The similarity rules as the code applies them, for the screen."""
    return {"fields": [{"field": LABELS[f], "weight": w, "rule": RULES[k]} for f, (k, w) in FIELDS.items()],
            "min_fields": MIN_FIELDS, "min_score": MIN_SCORE, "agree_at": 0.5}


MIN_FIELDS = 4  # a similarity resting on fewer fields than this is not shown as a lead


def _ok(c: dict, need_services: bool = True) -> bool:
    return c["score"] is not None and c["fields"] >= MIN_FIELDS and (not need_services or "Services" in c["agree"] + c["differ"])


def _real(*recs) -> bool:
    return all(r["scenario"] == "real" for r in recs)


def _stamp(recs: list, currencies: dict) -> None:
    """Give every record its deal's declared currency. No conversion is done anywhere: revenue is only ever set against
    revenue in the same currency (see compare and _ranges)."""
    for r in recs:
        r["currency"] = (currencies.get(r["deal"]) or r["currency"] or "").upper()


def analyse(book: dict, deals=None, currencies: dict | None = None) -> dict:
    """The comparison. `deals`: the deal keys the app holds (projects.json). Rows of any other deal (a deal that was
    removed from the app) are left out entirely: no target, comparable, pair,
    shared firm or finding mentions them, even while the workbook still has their rows. None keeps every deal."""
    keep = None if deals is None else {str(d).lower() for d in deals}
    targets = [t for t in (record(r, "target") for r in book.get("deals", [])) if keep is None or t["deal"] in keep]
    peers = [p for p in (record(r, "peer") for r in book.get("peers", [])) if keep is None or p["deal"] in keep]
    allrec = targets + peers
    _stamp(allrec, {str(k).lower(): v for k, v in (currencies or {}).items()})
    codes = sorted({r["currency"] for r in allrec if r["currency"] and r["revenue"] is not None})
    cur_note = SAME_CURRENCY if len(codes) > 1 else f"Revenue is in {codes[0]} throughout." if codes else SAME_CURRENCY
    ranges = _ranges(allrec)
    by_deal = defaultdict(list)
    for p in peers:
        by_deal[p["deal"]].append(p)

    # 1. Targets against each other
    pairs = []
    for i, a in enumerate(targets):
        for b in targets[i + 1:]:
            c = compare(a, b, ranges)
            pairs.append({"a": a["deal"], "b": b["deal"], **c, "basis": "real" if _real(a, b) else "includes synthetic or fictional"})
    pairs.sort(key=lambda p: -(p["score"] or 0))

    # 2. Each target against its own peers, field by field
    position = {}
    for t in targets:
        ps = by_deal.get(t["deal"], [])
        fields = []
        for f in ("services", "ownership", "country", "region"):
            if not t[f]:
                continue
            known = [p for p in ps if p[f]]
            for tag in sorted(t[f]):
                n = sum(1 for p in known if tag in p[f])
                fields.append({"field": LABELS[f], "value": tag, "peers_with": n, "peers_known": len(known)})
        groups = Counter(p["group"] for p in ps)
        ev = Counter(p["evidence"] for p in ps)
        own = Counter(o for p in ps for o in p["ownership"])
        scored = sorted((x for x in ({"peer": p["code"], "group": p["group"], **compare(t, p, ranges)} for p in ps) if _ok(x, bool(t["services"]))),
                        key=lambda x: -(x["score"] or 0))
        position[t["deal"]] = {"target": t["code"], "peers": len(ps), "groups": dict(groups), "evidence": dict(ev),
                               "ownership": dict(own), "fields": fields, "closest_peers": scored[:5]}

    # 3. The same firm in more than one deal's peer set
    ent = defaultdict(list)
    for p in peers:
        if p["entity"]:
            ent[p["entity"]].append(p)
    shared = []
    for e, rows in sorted(ent.items()):
        deals = sorted({r["deal"] for r in rows})
        if len(deals) > 1:
            shared.append({"entity": e, "deals": deals, "codes": [f"{r['deal']}:{r['code']}" for r in rows],
                           "consolidating": any(r["ownership"] & CONSOLIDATING for r in rows)})

    # 4. Other deals' peers that look like this target (comps or candidates the team has not listed)
    cross = {}
    for t in targets:
        own_ents = {p["entity"] for p in by_deal.get(t["deal"], []) if p["entity"]}
        cand = []
        for p in peers:
            if p["deal"] == t["deal"] or (p["entity"] and p["entity"] in own_ents) or p["sector"] != t["sector"]:
                continue
            c = compare(t, p, ranges)
            if _ok(c, bool(t["services"])) and c["score"] >= MIN_SCORE:
                cand.append({"peer": f"{p['deal']}:{p['code']}", "entity": p["entity"], **c})
        cand.sort(key=lambda x: -x["score"])
        dedup, seen = [], set()
        for c in cand:
            key = c["entity"] or c["peer"]
            if key not in seen:
                seen.add(key)
                dedup.append(c)
        cross[t["deal"]] = dedup[:8]

    findings = _findings(targets, by_deal, shared, position, cross, pairs)
    look = look_at(targets, peers, by_deal, ranges, position)
    return {"deals": [{"deal": t["deal"], "target": t["code"], "scenario": t["scenario"], "sector": t["sector"],
                       "peers": len(by_deal.get(t["deal"], []))} for t in targets],
            "pairs": pairs, "position": position, "shared_entities": shared, "cross_candidates": cross,
            "findings": findings, "worth_a_look": look["items"], "look_screens": look["screens"], "method": method(),
            "notes": [cur_note, f"{len(targets)} deals and {len(peers)} comparable rows. "
                                            "With fewer than 5 real deals, findings are observations, not patterns."]}


def by_deal_all(by_deal) -> list:
    return [p for ps in by_deal.values() for p in ps]


def _findings(targets, by_deal, shared, position, cross, pairs) -> list:
    out = []

    def add(text, support, records, basis):
        out.append({"text": text, "support": support, "records": records[:12], "basis": basis,
                    "label": "requires_verification"})

    cons_shared = [s for s in shared if s["consolidating"]]
    if cons_shared:
        add(f"{len(cons_shared)} consolidator or platform firm(s) appear in more than one deal's peer set "
            f"({', '.join(s['entity'] for s in cons_shared)}): the same buyers are active across these markets.",
            f"{len(cons_shared)} entities", [c for s in cons_shared for c in s["codes"]], "real")
    if shared:
        pairs_by = Counter(tuple(s["deals"]) for s in shared)
        for deals, n in pairs_by.items():
            add(f"{n} firms sit in both the {' and '.join(deals)} peer sets: the two deals draw on one regional market.",
                f"{n} shared entities", [s["entity"] for s in shared if tuple(s["deals"]) == deals], "real")
    for t in targets:
        ps = by_deal.get(t["deal"], [])
        if not ps:
            continue
        cons = [p for p in ps if p["ownership"] & CONSOLIDATING]
        if cons:
            add(f"{len(cons)} of {len(ps)} {t['deal']} comparables are platforms, public or sponsor-backed: "
                "the market is consolidating, so the client may meet these buyers in a process.",
                f"{len(cons)}/{len(ps)}", [p["id"] for p in cons], "real" if _real(*ps) else "includes fictional")
        claims = sum(1 for p in ps if p["evidence"] in ("company_claim", "requires_verification"))
        if claims and claims / len(ps) >= 0.4:
            add(f"{claims} of {len(ps)} {t['deal']} comparables rest on company claims or unchecked entries: "
                "verify before using them to support a price.", f"{claims}/{len(ps)}", [p["id"] for p in ps if p["evidence"] in ("company_claim", "requires_verification")],
                "real" if _real(*ps) else "includes fictional")
        vocab = {tag for p in by_deal_all(by_deal) if p["sector"] == t["sector"] for tag in p["services"]}
        for f in position.get(t["deal"], {}).get("fields", []):
            if f["field"] == "Services" and f["value"] in vocab and f["peers_known"] >= 5 and f["peers_with"] / f["peers_known"] <= 0.25:
                add(f"{t['deal']}: the target offers '{f['value']}', which only {f['peers_with']} of {f['peers_known']} "
                    "comparables list. That is a difference to explain in the price, or a peer gap to fill.",
                    f"{f['peers_with']}/{f['peers_known']}", [t["id"]], "real" if _real(t, *ps) else "includes synthetic or fictional")
        for c in cross.get(t["deal"], [])[:3]:
            add(f"{c['peer']} (from another deal) resembles the {t['deal']} target (score {c['score']}; agree on "
                f"{', '.join(c['agree'])}; differ on {', '.join(c['differ']) or 'nothing'}) but is not in its peer set: "
                "consider it as a comparable.",
                f"{c['fields']} fields compared", [t["id"], c["peer"]], "real" if t["scenario"] == "real" else "includes synthetic or fictional")
    alike = [p for p in pairs if p["score"] is not None and p["score"] >= MIN_SCORE and p["fields"] >= MIN_FIELDS]
    if alike:
        p = alike[0]
        add(f"Closest pair of targets: {p['a']} and {p['b']} (score {p['score']}). They agree on {', '.join(p['agree']) or 'nothing'}"
            f" and differ on {', '.join(p['differ']) or 'nothing'}.", f"{p['fields']} fields compared", [p["a"], p["b"]], p["basis"])
    return out


# ---- Worth a look: statistical screens that list what the similarity score does not ask about ----
MIN_POP = 8  # a range screen needs at least this many records holding a value; with fewer, a "range" is not meaningful
NUMERIC = ("revenue", "adj_margin", "recurring_share")
CAP_PER_SCREEN = 6


def _lc(f: str) -> str:
    """A field label in running text: 'Adjusted EBITDA margin' -> 'adjusted EBITDA margin'."""
    return LABELS[f][0].lower() + LABELS[f][1:]


def _fmt(f: str, v: float, cur: str = "") -> str:
    """A value for the screen; revenue carries its currency code, because nothing is converted."""
    return f"{cur} {v:,.0f}".strip() if f == "revenue" else f"{v:g}"


def _fences(vals: list):
    """(low fence, high fence, first quartile, third quartile): Tukey's rule, 1.5 × the middle-half spread."""
    s = sorted(vals)
    n = len(s)

    def q(p):
        k = (n - 1) * p
        i = math.floor(k)
        j = min(i + 1, n - 1)
        return s[i] + (s[j] - s[i]) * (k - i)

    q1, q3 = q(0.25), q(0.75)
    iqr = q3 - q1
    return q1 - 1.5 * iqr, q3 + 1.5 * iqr, q1, q3


def look_at(targets: list, peers: list, by_deal: dict, ranges: dict, position: dict) -> dict:
    """Candidate surprises, found without any model. Each says which screen found it, the values behind it and how many
    records it was measured against; each is a lead (`requires_verification`), never a conclusion. A screen that cannot
    run (too few records) says so instead of staying silent. When AI is switched on, the summary also reads these; it can
    cite them but not add numbers (inference.py)."""
    screens = {k: {"screen": k, "found": 0, "ran": [], "skipped": []} for k in
               ("Target outside its comparables' range", "Comparable far from the others", "Nothing in the peer set matches",
                "One firm, two descriptions", "Possible duplicate firm")}
    items = []

    def add(screen, text, support, records, basis, evidence):
        screens[screen]["found"] += 1
        items.append({"screen": screen, "text": text, "support": support, "records": records[:12], "basis": basis,
                      "label": "requires_verification", "evidence": evidence})

    def basis(*recs):
        return "real" if _real(*recs) else "includes synthetic or fictional"

    # 1 and 2: a number outside the range its own peer set clusters in (target, then each comparable)
    s1, s2 = screens["Target outside its comparables' range"], screens["Comparable far from the others"]
    for t in targets:
        ps = by_deal.get(t["deal"], [])
        if not ps:
            continue
        for f in NUMERIC:
            vals = [p[f] for p in ps if p[f] is not None]
            if len(vals) < MIN_POP:
                s1["skipped"].append(f"{t['deal']} {_lc(f)}: {len(vals)} with a value, {MIN_POP} needed")
                continue
            lo, hi, q1, q3 = _fences(vals)
            if hi == lo or q1 == q3:
                s1["skipped"].append(f"{t['deal']} {_lc(f)}: the comparables do not vary, so there is no range")
                continue
            s1["ran"].append(f"{t['deal']} {_lc(f)} ({len(vals)} comparables)")
            cur = t["currency"]
            span = f"{_fmt(f, q1, cur)} to {_fmt(f, q3, cur)}"
            v = t[f]
            if v is not None and (v < lo or v > hi):
                side = "above" if v > hi else "below"
                add("Target outside its comparables' range",
                    f"{t['deal']}: the target's {_lc(f)} ({_fmt(f, v, cur)}) is {side} where its {len(vals)} comparables cluster ({span}). "
                    "Either it is a real difference to explain in the price, or the comparables are the wrong set.",
                    f"{len(vals)} comparables with a value", [t["id"]], basis(t, *ps),
                    [{"what": "Target " + _lc(f), "value": _fmt(f, v, cur)}, {"what": "Comparables' middle half", "value": span},
                     {"what": "Comparables with a value", "value": str(len(vals))}])
            far = sorted(((max(lo - p[f], p[f] - hi), p) for p in ps if p[f] is not None and (p[f] < lo or p[f] > hi)),
                         key=lambda x: -x[0])
            for _, p in far[:CAP_PER_SCREEN]:
                add("Comparable far from the others",
                    f"{p['id']}: its {_lc(f)} ({_fmt(f, p[f], cur)}) is far from the rest of the {t['deal']} comparables ({span}). "
                    "Check the entry against its source before relying on it.",
                    f"{len(vals)} comparables with a value", [p["id"]], basis(p),
                    [{"what": p["id"] + " " + _lc(f), "value": _fmt(f, p[f], cur)}, {"what": "Comparables' middle half", "value": span},
                     {"what": "Comparables with a value", "value": str(len(vals))}])
    # 3: a target tag that no comparable carries (services are covered by the findings)
    s3 = screens["Nothing in the peer set matches"]
    for t in targets:
        ps = by_deal.get(t["deal"], [])
        for f in ("ownership", "country", "region"):
            known = [p for p in ps if p[f]]
            if not t[f]:
                continue
            if len(known) < MIN_POP:
                s3["skipped"].append(f"{t['deal']} {_lc(f)}: {len(known)} comparables list it, {MIN_POP} needed")
                continue
            s3["ran"].append(f"{t['deal']} {_lc(f)} ({len(known)} comparables)")
            for tag in sorted(t[f]):
                if all(tag not in p[f] for p in known):
                    add("Nothing in the peer set matches",
                        f"{t['deal']}: no comparable lists '{tag}' as its {_lc(f)}, and the target does. "
                        "That is a difference to explain in the price, or a gap in the peer set to fill.",
                        f"0 of {len(known)} comparables", [t["id"]], basis(t, *known),
                        [{"what": "Target " + _lc(f), "value": tag}, {"what": "Comparables listing it", "value": f"0 of {len(known)}"}])
    # 4: the same firm entered in two deals' peer sets with different facts
    s4 = screens["One firm, two descriptions"]
    ent = defaultdict(list)
    for p in peers:
        if p["entity"]:
            ent[p["entity"]].append(p)
    for e, rows in sorted(ent.items()):
        if len({r["deal"] for r in rows}) < 2:
            continue
        s4["ran"].append(e)
        for i, a in enumerate(rows):
            for b in rows[i + 1:]:
                if a["deal"] == b["deal"]:
                    continue
                diffs, ev = [], []
                if a["sector"] and b["sector"] and a["sector"] != b["sector"]:
                    diffs.append("sector")
                    ev += [{"what": a["id"] + " sector", "value": a["sector"]}, {"what": b["id"] + " sector", "value": b["sector"]}]
                for f in ("ownership", "country"):
                    if a[f] and b[f] and a[f] != b[f]:
                        diffs.append(_lc(f))
                        ev += [{"what": a["id"] + " " + _lc(f), "value": _show(f, a)}, {"what": b["id"] + " " + _lc(f), "value": _show(f, b)}]
                if a["revenue"] and b["revenue"] and a["currency"] == b["currency"] and max(a["revenue"], b["revenue"]) / min(a["revenue"], b["revenue"]) > 1.25:
                    diffs.append("revenue")
                    ev += [{"what": a["id"] + " revenue", "value": _show("revenue", a)}, {"what": b["id"] + " revenue", "value": _show("revenue", b)}]
                if diffs:
                    add("One firm, two descriptions",
                        f"{e} is in both the {a['deal']} and {b['deal']} peer sets, but the two entries disagree on {', '.join(diffs)}. "
                        "One entry may be wrong, or the firm changed between them.",
                        "2 entries", [a["id"], b["id"]], basis(a, b), ev)
    # 5: two entries with different firm ids that agree on everything, with revenue within 2%
    s5 = screens["Possible duplicate firm"]
    near = []
    for i, a in enumerate(peers):
        for b in peers[i + 1:]:
            if a["entity"] and a["entity"] == b["entity"]:
                continue
            c = compare(a, b, ranges)
            twin_rev = a["revenue"] and b["revenue"] and a["currency"] == b["currency"] and max(a["revenue"], b["revenue"]) / min(a["revenue"], b["revenue"]) <= 1.02
            if c["score"] is not None and c["score"] >= 0.95 and c["fields"] >= 6 and twin_rev:  # revenue within 2%: close is not enough
                near.append((c, a, b))
    s5["ran"].append(f"{len(peers)} comparables, pair by pair")
    for c, a, b in sorted(near, key=lambda x: -x[0]["score"])[:CAP_PER_SCREEN]:
        add("Possible duplicate firm",
            f"{a['id']} and {b['id']} have different firm ids but agree on all {c['fields']} fields compared (score {c['score']}), "
            "revenue within 2%. They may be the same firm listed twice.",
            f"{c['fields']} fields compared", [a["id"], b["id"]], basis(a, b),
            [{"what": d["field"], "value": f"{d['a']} / {d['b']}"} for d in c["detail"]])
    out = []
    for s in screens.values():
        s["skipped"] = s["skipped"][:12]
        s["ran"] = s["ran"][:12]
        out.append(s)
    return {"items": items, "screens": out}
