"""Sources and rationale for the figures in Diligence Workspace (Q&A), for every deal.

Each deal's list lives in backend/app/deals/<deal>.json (workbook, tab ids, and one row per question: id, category,
question, figure, sheet, cell, why). One list, three uses: the Excel export's Sources sheet, the 'why this value'
answer in the click-any-number popover, and the Questions and answers table on the deal's dashboard screen.
A new deal adds its file; no code changes. QA, WORKBOOK, GID and link() below are the default deal's, for old callers.
"""
import json
import pathlib

from . import catalog

DIR = pathlib.Path(__file__).with_name("deals")


def deal(key: str | None = None) -> dict:
    """One deal's sources file ({} if it has none); with no key, the default deal's."""
    p = DIR / f"{key or catalog.DEFAULT_PROJECT}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def qa(key: str | None = None) -> list[tuple]:
    """(id, category, question, figure, sheet, cell, why) rows for one deal."""
    return [(r["id"], r["category"], r["question"], r["figure"], r["sheet"], r["cell"], r["why"]) for r in deal(key).get("qa", [])]


def link(sheet: str, cell: str, key: str | None = None) -> str:
    d = deal(key)
    url, gid = d.get("sheet_url", ""), d.get("gid", {}).get(sheet)
    if gid is None or "{gid}" not in url:  # a tab this list does not know: open the workbook rather than fail the export
        return url.split("#")[0]
    return url.format(gid=gid, cell=cell.split(":")[0])


_D = deal()
WORKBOOK, SHEET_URL, GID, QA = _D.get("workbook", ""), _D.get("sheet_url", ""), _D.get("gid", {}), qa()
