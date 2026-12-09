"""The adjustable dashboard's price, for any deal that has a `dashboard` block in backend/app/deals/<deal>.json.

The same arithmetic runs in the browser (backend/live/deal_dashboard_live.html) and in the Excel export (export_xlsx.build_deal,
as live formulas). With the inputs at their defaults it gives the workpaper's own price for each case; a test checks that.

Price = weighted enterprise value of the deal's methods less its deductions.
  dcf        free cash flow of years first..last discounted 1, 2, 3... years, plus a terminal value on the last year
             (growth in perpetuity on its free cash flow, or an exit multiple of its EBITDA), discounted the same
  multiple   a multiple of one forecast line in one year
  per_unit   a number of units times a value per unit
Deductions: each amount times the share deducted.
EBITDA by year can be moved by a percentage; free cash flow moves by the change after tax at the deal's rate.
"""
from __future__ import annotations


def defaults(cfg: dict) -> dict:
    """The inputs as the workpaper sets them."""
    a: dict = {"case": "base", "client": cfg["client"], "adj": [0.0] * len(cfg["years"])}
    for mth in cfg["methods"]:
        k = mth["key"]
        a[f"w_{k}"] = mth["weight"]
        for f in ("rate", "growth", "exit", "multiple", "units", "per"):
            if f in mth:
                a[f"{k}_{f}"] = mth[f]
        if "terminal" in mth:
            a[f"{k}_terminal"] = mth["terminal"]
    for d in cfg["deductions"]:
        a[f"d_{d['key']}"] = d["share"]
    return a


def _num(v, lo: float = -1e12, hi: float = 1e12) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise ValueError("not a number")
    if x != x or not lo <= x <= hi:
        raise ValueError("out of range")
    return x


def clean(cfg: dict, raw: dict) -> dict:
    """Inputs from the browser, checked: unknown keys dropped, numbers bounded, defaults for anything missing."""
    a = defaults(cfg)
    if not isinstance(raw, dict):
        return a
    if raw.get("case") in cfg["cases"]:
        a["case"] = raw["case"]
    for k, v in raw.items():
        if k in a and k not in ("case", "adj") and not k.endswith("_terminal"):
            a[k] = _num(v)
        elif k.endswith("_terminal") and k in a and v in ("growth", "exit"):
            a[k] = v
    if isinstance(raw.get("adj"), list):
        a["adj"] = [_num(x, -100, 1000) for x in raw["adj"][: len(cfg["years"])]] + a["adj"][len(raw["adj"]):]
    return a


def forecast(cfg: dict, a: dict) -> dict:
    """The case's lines with the reader's EBITDA moves applied (free cash flow follows after tax)."""
    L = {k: list(v) for k, v in cfg["cases"][a["case"]]["lines"].items()}
    t = cfg.get("tax", 0) / 100
    for i, p in enumerate(a["adj"]):
        if p and "Adjusted EBITDA" in L:
            d = L["Adjusted EBITDA"][i] * p / 100
            L["Adjusted EBITDA"][i] += d
            if "Unlevered free cash flow" in L:
                L["Unlevered free cash flow"][i] += d * (1 - t)
    return L


def price(cfg: dict, a: dict) -> dict:
    L = forecast(cfg, a)
    methods, wsum, ev = [], 0.0, 0.0
    for m in cfg["methods"]:
        k = m["key"]
        if m["kind"] == "dcf":
            r, g = a[f"{k}_rate"] / 100, a[f"{k}_growth"] / 100
            fcf = L[m["fcf"]][m["first"]: m["last"] + 1]
            pv = [v / (1 + r) ** (i + 1) for i, v in enumerate(fcf)]
            if a[f"{k}_terminal"] == "exit":
                tv = L[m["ebitda"]][m["last"]] * a[f"{k}_exit"]
            else:
                tv = fcf[-1] * (1 + g) / (r - g) if r > g else float("nan")
            pv_tv = tv / (1 + r) ** len(fcf)
            v, detail = sum(pv) + pv_tv, {"fcf": fcf, "pv": pv, "tv": tv, "pv_tv": pv_tv}
        elif m["kind"] == "multiple":
            v, detail = L[m["line"]][m["year"]] * a[f"{k}_multiple"], {}
        else:
            v, detail = a[f"{k}_units"] * a[f"{k}_per"], {}
        w = a[f"w_{k}"]
        methods.append(dict(key=k, label=m["label"], ev=v, weight=w, **detail))
        wsum += w
        ev += w * v
    ev = ev / wsum if wsum else float("nan")
    deds = [dict(key=d["key"], label=d["label"], amount=d["amount"], share=a[f"d_{d['key']}"],
                 value=d["amount"] * a[f"d_{d['key']}"] / 100) for d in cfg["deductions"]]
    eq = ev - sum(d["value"] for d in deds)
    return {"lines": L, "methods": methods, "ev": ev, "deductions": deds, "equity": eq, "client": a["client"],
            "gap": eq - a["client"]}
