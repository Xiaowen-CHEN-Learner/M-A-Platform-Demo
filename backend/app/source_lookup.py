"""Find the workpaper cell behind any number shown in Diligence Workspace.

When someone clicks a number in the deployed app, the page sends the number as displayed, its row label and its
column header. This module searches the workpapers that screen draws on (exported from Google Sheets as the
signed-in user) for cells holding that value, ranks them by row label and column header, and returns the sheet,
cell, formula and the basis text written beside it. Nothing is stored except an in-memory index per file version.
"""
from __future__ import annotations

import io
import re

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

from . import sources as SRC

# Which workbooks a screen searches now comes from catalog.py (any deal, any new workpaper). BOOKS is kept for
# reference and for callers that still ask by kind.
BOOKS = {  # kind -> file-name prefix in 02_Data_and_Models (newest version is used)
    "model": "MNA_Data_ProjectThermostatPriceScenarios_",
    "data-pack": "MNA_Data_ProjectThermostatFinancials_",
    "comparables": "MNA_Data_ProjectThermostatComparables_",
}
SCREEN_BOOKS = {"Comparables": ["comparables", "model"]}
DEFAULT_BOOKS = ["model", "data-pack"]

# Tab ids for the versions known when this was written; another version links to the workbook, not the cell.
KNOWN_GIDS = {
    "PRICE_WORKBOOK_SHEET_ID": dict(SRC.GID),  # price and scenarios v10
    "1lXrLzbLDurdNW2ZgE5J-MOzTtnJJbbJTstzR1Z53yM4": {"Price & Scenarios": 164567561, "Valuation matrices": 530550814, "Write-down sensitivity": 484335899,
        "Cash flow value": 996066350, "FY27 FY29 Forecast base": 860187490, "FY27 FY29 Forecast bull": 1750954231,
        "FY27 FY29 Forecast bear": 814010844, "FY2026 actual": 1139888601, "Data provided by client": 512271487},  # v09
    "1SkE1nHC5Ts22S4QRBPwSMo6nG9GukZXl7P8c3vznH2k": {"README": 585486439, "Inputs": 1522718279, "FY26_AsReported": 972833124, "FY26_Statements": 125322712,
        "FY26_Analysis": 2071239496, "FY26_CashFlow": 1836275000, "WIP_Inventory": 815177379, "Adjustments": 1691369045,
        "Baseline": 984262756, "NetDebt": 587765743, "Projections": 1497405075, "Valuation": 1185720158,
        "DCF_CrossCheck": 807722492, "LBO": 1267316267, "QoE_Tracker": 1076911533, "Checks": 1642464576},  # DCF and LBO model v03
    "1E7TJXXmfEjQzlXCYtLeAo8veSaEdh3n7wwWcAeIdvn0": {"Price & Scenarios": 328305410, "Valuation matrices": 1773205647,
        "FY27 FY29 Forecast base": 1222759910, "FY27 FY29 Forecast bull": 2032714622, "FY27 FY29 Forecast bear": 1216693214,
        "FY2026 actual": 245629449, "Data provided by client": 2096737504},  # v08
    "178gF_CVBVLWeo0SuPTCmXeTsbKVNG6xOy_oRDpRjmkw": {"Price & Scenarios": 258783155, "Valuation matrices": 610829035,
        "FY26 FY28 Forecast base": 196407151, "FY26 FY28 Forecast bull": 1611049188, "FY26 FY28 Forecast bear": 980316041,
        "Data provided by client": 1101353890},  # v07
    "1ZlaMD25J-WrHrQ7G7LZSHWfrWE6kRiPR-tMqbVWNtnw": {"Price & Scenarios": 441841920, "FY26 FY27 Forecast base": 1270374219,
        "FY26 FY27 Forecast bull": 463337420, "Data provided by client": 1403073430, "Valuation matrices": 1412752761},  # v06
    "1G32lILxF1W9bXCs4seVS2GCNn-xjZz9D0WlaxInUH8c": {"README": 650026786, "Facts": 551879571, "Wide": 1843244994,
        "Checks": 882603733, "Combined": 8667505, "QoE_Issues": 167057289, "ModelInputMap": 1858256268},
    "10D60KJY-YJ34Cp4JTOxi1iRpSc3P3g8maTfzbAwfriM": {"README": 98846987, "Peers": 1212792199, "Transactions": 1868530308,
        "Benchmarks": 1887205682, "Exclusions": 1832791505, "Sources": 957819827},
    "12VBXzxMikjas_iI4WwHiX_4gY-F7hy84UGaaPXgoppU": {"Guide": 0, "Dashboard": 1016183582, "Inputs": 1251901423,
        "Operating": 714205484, "Working Capital": 2985922, "Valuation": 1730180785, "Cash Flow": 1698191820,
        "Debt Schedule": 636167861, "Returns": 2102128990, "Sensitivities": 884234244, "Scenarios": 545795010,
        "Checks": 1616275911},
}

_CACHE: dict = {}  # file_id -> (modifiedTime, index)
NUM = re.compile(r"^[−\-–]?\(?[−\-–]?(?:C?\$|US\$)?\s*\d[\d,]*(?:\.\d+)?\s*(?:%|x|k|K|M|m)?\)?$")


def parse_display(text: str):
    """'C$1,250,300' -> (1250300, 0.5, False); '11.0%' -> (0.11, 0.0005, True); '(175,140)' -> (-175140, 0.5, False)."""
    s = (text or "").strip().replace(" ", " ")
    if not s or not NUM.match(s):
        return None
    neg = s.startswith(("−", "-", "–", "(")) or "(−" in s or "(-" in s
    core = re.sub(r"[^\d.,%xkKmM]", "", s)
    unit = core[-1] if core and core[-1] in "%xkKmM" else ""
    digits = core.rstrip("%xkKmM").replace(",", "")
    if not digits or digits.count(".") > 1:
        return None
    dec = len(digits.split(".")[1]) if "." in digits else 0
    v = float(digits)
    tol = 0.5 * 10 ** -dec
    pct = unit == "%"
    if pct:
        v, tol = v / 100, tol / 100
    elif unit in "kK" and unit:
        v, tol = v * 1e3, tol * 1e3
    elif unit in "mM" and unit:
        v, tol = v * 1e6, tol * 1e6
    return (-v if neg else v), tol, pct


def _text(c) -> str:
    return c.strip() if isinstance(c, str) else ""


def build_index(data: bytes) -> list:
    """Every numeric cell: sheet, cell, value, formula, row label, column header, basis text."""
    vals = load_workbook(io.BytesIO(data), data_only=True, read_only=False)
    forms = load_workbook(io.BytesIO(data), data_only=False, read_only=False)
    out = []
    for ws in vals.worksheets:
        fs = forms[ws.title]
        grid = [[c.value for c in row] for row in ws.iter_rows()]
        for r, row in enumerate(grid):
            label = next((_text(v) for v in row[:3] if _text(v) and not _text(v).startswith("=")), "")
            texts = [(_text(v), j) for j, v in enumerate(row) if _text(v)]
            basis = next((t for t, j in reversed(texts) if len(t) > 15 and t != label), "")
            for j, v in enumerate(row):
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    continue
                header = ""
                for rr in range(r - 1, max(-1, r - 60), -1):
                    h = grid[rr][j] if j < len(grid[rr]) else None
                    if _text(h):
                        header = _text(h)
                        break
                f = fs.cell(r + 1, j + 1).value
                out.append({"sheet": ws.title, "cell": f"{get_column_letter(j + 1)}{r + 1}", "value": float(v),
                            "formula": f if isinstance(f, str) and f.startswith("=") else "",
                            "label": label, "header": header, "basis": basis})
    return out


def cached_index(file_id: str, modified: str, fetch) -> list:
    hit = _CACHE.get(file_id)
    if hit and hit[0] == modified:
        return hit[1]
    idx = build_index(fetch())
    _CACHE[file_id] = (modified, idx)
    return idx


def _words(s: str) -> set:
    return {w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if len(w) > 1 and w not in {"the", "and", "of", "in", "c"}}


def rank(index: list, target: float, tol: float, pct: bool, label: str, col: str) -> list:
    lw, cw = _words(label), _words(col)
    found = []
    for c in index:
        v = c["value"]
        exact = abs(v - target) <= tol + 1e-9
        flipped = not exact and abs(v + target) <= tol + 1e-9
        if not (exact or flipped):
            continue
        score = 3.0 if exact else 2.0
        cl = _words(c["label"])
        if lw and cl:
            score += 3.0 * len(lw & cl) / len(lw | cl)
        if cw and cw & _words(c["header"]):
            score += 1.5
        if c["formula"]:
            score += 0.3
        found.append((score, c))
    found.sort(key=lambda x: -x[0])
    return [c for _, c in found[:3]]


def link(file_id: str, web_link: str, sheet: str, cell: str, gids: dict | None = None) -> str:
    gid = (gids if gids is not None else KNOWN_GIDS.get(file_id, {})).get(sheet)
    if gid is None:
        return web_link
    return f"https://docs.google.com/spreadsheets/d/{file_id}/edit#gid={gid}&range={cell}"


def qa_for(sheet: str, cell: str, deal: str | None = None):
    """The curated Q&A row for this cell of the deal's price workbook, if there is one."""
    for qid, _cat, q, _fig, s, c, why in SRC.qa(deal):
        if s != sheet:
            continue
        if not c or not c[0].isalpha():
            continue
        lo, _, hi = c.partition(":")
        if cell == lo or (hi and _between(cell, lo, hi)):
            return {"id": qid, "question": q, "why": why}
    return None


def _between(cell: str, lo: str, hi: str) -> bool:
    def split(a):
        m = re.match(r"([A-Z]+)(\d+)", a)
        return m.group(1), int(m.group(2))
    (cc, cr), (lc, lr), (hc, hr) = split(cell), split(lo), split(hi)
    return lc <= cc <= hc and lr <= cr <= hr

