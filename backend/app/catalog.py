"""Source catalog: which deal and which screens each project file belongs to.

Works for every deal, not just Project Thermostat. The backend walks the project folder on the Drive (as the
signed-in user, read-only) and passes each file through `classify`. A file is tied to:

* a project, read from its name (`...ProjectThermostat...`, `Project_Intermission_...`) or
  from an alias for older names (`MNA_Data_PeerAttributeSheet_...` is Project Thermostat);
* one or more screens, read from the topic words in its name (Financials, PriceScenarios, Comparables, Legal...).
  Every file is also listed on Documents.

Anyone on the team can override both without code: put a line in the file's Drive description, e.g.
`project: thermostat; screens: Legal, Workforce`. Nothing here edits a file.
"""
from __future__ import annotations

import json
import pathlib
import re

# Known projects, from projects.json (the one list of deals, shared with tools/build_static.py).
# A project that is not listed is still picked up from its file names ("Project<Name>").
REGISTRY = json.loads((pathlib.Path(__file__).with_name("projects.json")).read_text(encoding="utf-8"))
CURRENCIES = {k: v.get("currency_code", "") for k, v in REGISTRY["projects"].items()}  # each deal's currency (CAD, USD)
PROJECTS = {k: {"name": v["name"], "tagline": v.get("tagline", ""), "only_screen": None, "workbooks": v.get("workbooks", {})}
            for k, v in REGISTRY["projects"].items()}
# Older names with no project word. "all" = client-wide files shown on every deal (e.g. the data-residency memo).
ALIASES = {
    "PeerAttributeSheet": "thermostat",
    "Law25": "all", "DataResidency": "all", "DealRepository": "all",
}
SCREEN_PROJECT: dict = {}  # screens that belong to one project; the rest default to DEFAULT_PROJECT
DEFAULT_PROJECT = REGISTRY["default"]  # the deal the top-level screens show
NOT_PROJECTS = {"team", "member", "memory", "instructions", "plan", "goal", "files", "name", "setup", "intro", "first"}

# Topic word in the file name -> screens. Checked in order; a file can match several rows.
TOPICS = [
    (("dealrepository",), ("Repository",)),
    (("financials", "tieout", "datapack", "qoe", "qualityofearnings", "trialbalance", "ledger", "bankstatement"),
     ("Financials", "Evidence", "Main")),
    (("pricescenarios", "forecast", "acquisitionmodel", "valuation", "model", "scenario", "dcf"),
     ("Model", "Dashboard", "Main", "HowItWorks", "Scenarios")),  # Scenarios (Three scenarios) last: the order on the older screens stays as it was
    (("comparables", "comps", "peer", "transactions", "precedent"), ("Comparables", "Geography")),
    (("legal", "law25", "residency", "licens", "regulat", "contract", "lease", "litigation", "court"), ("Legal",)),
    (("workforce", "salary", "payroll", "employee", "headcount", "union", "benefit"), ("Workforce",)),
    (("leadership", "keyperson", "management", "orgchart", "director"), ("Leadership",)),
    (("geography", "reputation", "market", "territory", "customer", "competitor", "map"), ("Geography",)),
    (("evidence", "factcheck", "sources", "redteam", "audit"), ("Evidence",)),
    (("memo", "brief", "icmemo", "report", "deck", "presentation"), ("Reports",)),
    (("teaser", "dossier", "cim", "brochure", "nda", "loi", "termsheet"), ("Documents", "Main")),
]
ALL_SCREENS = ("Main", "Evidence", "Documents", "Financials", "Leadership", "Model", "Comparables", "Legal",
               "Geography", "Workforce", "Approvals", "Reports", "Dashboard", "Scenarios", "HowItWorks", "Questions", "Requests", "Ask", "Repository")
# "Questions" (appendix) is tied by a file's Drive description (`screens: ..., Questions`), not by a topic word above: the number
# look-up searches four workbooks at most, and names alone would put the data packs and an old forecast ahead of the two it needs.
SKIP_FOLDERS = ("99_archive", "archive", "old_chats", "chattranscript", "superseded")  # legacy or restricted
SHEET = "application/vnd.google-apps.spreadsheet"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
FOLDER = "application/vnd.google-apps.folder"

_PROJECT_RE = re.compile(r"Project[ _\-]?([A-Z][a-z]+)")
_VERSION_RE = re.compile(r"_v(\d+)(?:[_.\s]|$)")
_TAG_RE = re.compile(r"(project|screens?)\s*:\s*([^;\n]+)", re.I)


def skip_folder(name: str) -> bool:
    n = (name or "").lower().replace(" ", "_")
    return any(s in n for s in SKIP_FOLDERS)


def _tags(description: str) -> dict:
    out = {}
    for key, val in _TAG_RE.findall(description or ""):
        out["project" if key.lower() == "project" else "screens"] = val.strip()
    return out


def project_of(name: str, description: str = "") -> str | None:
    """Project key for a file, or None if the name ties it to no deal."""
    tag = _tags(description).get("project")
    if tag:
        return tag.strip().lower().replace("project", "").strip(" _-") or None
    for m in _PROJECT_RE.finditer(name or ""):
        if m.group(1).lower() not in NOT_PROJECTS:
            return m.group(1).lower()
    for alias, key in ALIASES.items():
        if alias in (name or ""):
            return key
    return None


def _norm_screen(s: str) -> str | None:
    s = re.sub(r"[^a-z]", "", s.lower())
    for screen in ALL_SCREENS:
        if s == screen.lower() or (len(s) > 3 and screen.lower().startswith(s)):
            return screen
    return {"overview": "Main", "dealoverview": "Main", "valuation": "Model", "qoe": "Financials",
            "comps": "Comparables", "reputation": "Geography", "gates": "Approvals", "ic": "Reports"}.get(s)


def screens_of(name: str, project: str | None, description: str = "") -> list[str]:
    """Screens a file belongs to. Documents is always included."""
    only = PROJECTS.get(project or "", {}).get("only_screen")
    if only and not _tags(description).get("screens"):
        return [only, "Documents"] if only != "Documents" else [only]
    tag = _tags(description).get("screens")
    if tag:
        picked = [s for s in (_norm_screen(t) for t in re.split(r"[,/]", tag)) if s]
    else:
        key = re.sub(r"[^a-z0-9]", "", (name or "").lower())
        picked = []
        for words, screens in TOPICS:
            if any(w in key for w in words):
                picked += [s for s in screens if s not in picked]
    if "Documents" not in picked:
        picked.append("Documents")
    return picked


def series_of(name: str) -> tuple[str, int]:
    """('MNA_Data_ProjectThermostatPriceScenarios', 7) for 'MNA_Data_ProjectThermostatPriceScenarios_draft_v07_XC'.
    Versions of one workpaper share a series whatever their status word or initials; the highest number is current."""
    base = re.sub(r"\.(xlsx|xls|csv|docx|pdf|pptx|md|txt)$", "", name or "", flags=re.I)
    m = _VERSION_RE.search(base)
    version = int(m.group(1)) if m else 0
    head = base[: m.start()] if m else base
    parts = head.split("_")
    if len(parts) >= 4 and parts[0] == "MNA" and parts[-1].lower() in {"draft", "review", "final", "approved"}:
        head = "_".join(parts[:-1])
    return head, version


def classify(f: dict) -> dict | None:
    """Catalog entry for one Drive file record, or None if it belongs to no deal (or is a folder)."""
    if f.get("mimeType") == FOLDER:
        return None
    project = project_of(f.get("name", ""), f.get("description", ""))
    if not project:
        return None
    series, version = series_of(f.get("name", ""))
    return {
        "id": f.get("id"), "name": f.get("name"), "mimeType": f.get("mimeType"),
        "modifiedTime": f.get("modifiedTime", ""), "webViewLink": f.get("webViewLink", ""),
        "editor": (f.get("lastModifyingUser") or {}).get("displayName", ""),
        "folder": f.get("_folder", ""), "project": project,
        "screens": screens_of(f.get("name", ""), project, f.get("description", "")),
        "series": series, "version": version,
        "workbook": f.get("mimeType") in (SHEET, XLSX),
    }


def current(entries: list[dict]) -> list[dict]:
    """Keep the newest version in each series (Google Sheet preferred over its same-name .xlsx copy)."""
    best: dict = {}
    for e in entries:
        key = (e["project"], e["series"])
        rank = (e["version"], e["mimeType"] == SHEET, e["modifiedTime"])
        if key not in best or rank > best[key][0]:
            best[key] = (rank, e)
    for e in entries:  # flag older versions so the panel can say so
        e["superseded"] = best[(e["project"], e["series"])][1] is not e
    return [e for _, e in best.values()]


def project_for_screen(screen: str, requested: str = "") -> str:
    return (requested or SCREEN_PROJECT.get(screen) or DEFAULT_PROJECT).lower()


def for_screen(entries: list[dict], screen: str, project: str, include_old: bool = False) -> list[dict]:
    """Files tied to this screen for this project, newest first."""
    pool = entries if include_old else current(entries)
    hits = [e for e in pool if e["project"] in (project, "all") and screen in e["screens"]]
    return sorted(hits, key=lambda e: e["modifiedTime"], reverse=True)


def workbooks_for(entries: list[dict], screen: str, project: str, limit: int = 4) -> list[dict]:
    """Workbooks the number lookup searches for this screen: the ones whose topic names this screen first,
    then the others tied to it, newest first within each group."""
    books = [e for e in for_screen(entries, screen, project) if e["workbook"]]
    books.sort(key=lambda e: (e["screens"].index(screen) if screen in e["screens"] else 99, e["mimeType"] != SHEET))
    return books[:limit]


def projects(entries: list[dict]) -> list[dict]:
    """Every deal found on the Drive, known or new, with a file count."""
    counts: dict = {}
    for e in current(entries):
        counts[e["project"]] = counts.get(e["project"], 0) + 1
    out = []
    for key, n in sorted(counts.items()):
        if key == "all":
            continue
        name = PROJECTS.get(key, {}).get("name") or f"Project {key.title()}"
        out.append({"key": key, "name": name, "files": n, "known": key in PROJECTS})
    return out
