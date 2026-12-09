"""AI compliance: may AI run on this deal's data? Computed per deal, from what the deal declares and how the app is set up.

The app is built as if every deal held real data. There is no exemption for synthetic or fictional deals: a deal is
compliant only when its record says so. Anything not declared counts against it (fail closed).

What a deal declares (backend/app/compliance.json, one entry per deal; changed by pull request, so git history is the
record of who changed what and when). Settings shows each deal's declarations as dropdowns: a reader changes them there,
sees the result (preview), and proposes the change as a pull request (proposed_file). Nothing is written by the app
until gate P1 closes:

  storage            {"service": "google-workspace" | "microsoft-365", "country": <code>}   where the files are kept
  users              {"countries": [<code>, ...]}                                             where the buyer's people sit
  no_personal_information   absent = the deal holds personal information (people, contacts, CRM records, payroll).
                            {"attested_by": "..", "on": "YYYY-MM-DD"} says the person named confirms it holds none.
  pia                {"acknowledged_by": "..", "on": "YYYY-MM-DD"}   the person named confirms a privacy impact
                            assessment is complete. The app does not keep the assessment or judge it.
  data_tier          {"tier": "T1" | "T2" | "T3", "note": ".."}   how the deal's files are classed. Shown, not used by the rule.

What the app works out for itself (never typed in):
  inference country  from the configured model provider, region and model (inference.jurisdiction)
  app country        from APP_REGION, the Cloud Run region the deploy sets (.github/workflows/deploy.yml)

Rule (Quebec private-sector privacy law, "Law 25", as the team reads it; counsel confirms):
  - every place the data touches is in Quebec  -> compliant
  - any place is outside Quebec and the deal holds personal information -> compliant only with the privacy impact
    assessment acknowledged
  - a deal that attests it holds no personal information (a named person and a date) needs no assessment and no
    storage or user countries: the cross-border rule is about personal information. The AI model must still be
    configured and the app's own region known
  - otherwise a place that is missing or unrecognised, or in a country the rule does not cover (RULED) -> not compliant

Agreements are not tracked here. Each service's own published terms apply (TERMS, shown on Settings).
Country codes are the keys of COUNTRIES; add a country by adding a line there. Only the RULED ones can make a deal
that holds personal information compliant; any other country needs counsel first.
"""
from __future__ import annotations

import json
import os
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
DECLARATIONS = HERE / "compliance.json"
REGISTRY = HERE / "projects.json"

QUEBEC = "CA-QC"
COUNTRIES = {  # code -> label shown in the Settings dropdowns. Outside Quebec means the law's cross-border step applies.
    "CA-QC": "Canada: Quebec",
    "CA-OTHER": "Canada: outside Quebec",
    "US": "United States",
    "GB": "United Kingdom",
    "IE": "Ireland",
    "FR": "France",
    "DE": "Germany",
    "NL": "Netherlands",
    "CH": "Switzerland",
    "MX": "Mexico",
    "AU": "Australia",
    "JP": "Japan",
    "SG": "Singapore",
    "IN": "India",
    "OTHER": "Another country",
}
RULED = ("CA-QC", "CA-OTHER", "US")  # the countries the team's rule covers; any other needs counsel first
DATA_TIERS = {"T1": "T1 public", "T2": "T2 confidential", "T3": "T3 restricted"}
FILE = "backend/app/compliance.json"  # its path in the repo, for the pull request
REPO = os.environ.get("GITHUB_REPO", "Xiaowen-CHEN-Learner/M-A-Platform-Demo")  # a client copy sets its own

STORAGE_SERVICES = {  # file storage the app can read
    "google-workspace": "Google Workspace shared drive",
    "microsoft-365": "Microsoft 365 (SharePoint / OneDrive)",
}
INFERENCE_SERVICES = {"anthropic": "Anthropic API", "vertex": "Google Cloud Vertex AI", "bedrock": "Amazon Bedrock"}
HOSTING_SERVICE = "Google Cloud Run"  # where this app runs

# Each service's own current published terms. Checked 8 Dec 2026; the links are the providers', so they stay current.
TERMS_CHECKED = "8 Dec 2026"
TERMS = {
    "Microsoft 365 / Azure": [
        ("Products and Services Data Protection Addendum", "https://www.microsoft.com/licensing/docs/view/Microsoft-Products-and-Services-Data-Protection-Addendum-DPA"),
    ],
    "Google Workspace / Google Cloud": [
        ("Cloud Data Processing Addendum (Customers)", "https://cloud.google.com/terms/data-processing-addendum"),
    ],
    "Anthropic API": [
        ("Commercial Terms of Service", "https://www.anthropic.com/legal/commercial-terms"),
        ("Data Processing Addendum", "https://www.anthropic.com/legal/data-processing-addendum"),
    ],
    "Amazon Bedrock / AWS": [
        ("AWS Service Terms (include the AWS Data Processing Addendum)", "https://aws.amazon.com/service-terms/"),
        ("Amazon Bedrock data protection", "https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html"),
    ],
}
# Which terms apply to which service
SERVICE_TERMS = {
    "google-workspace": "Google Workspace / Google Cloud",
    "microsoft-365": "Microsoft 365 / Azure",
    "anthropic": "Anthropic API",
    "vertex": "Google Workspace / Google Cloud",
    "bedrock": "Amazon Bedrock / AWS",
    "app": "Google Workspace / Google Cloud",
}

APP_REGIONS = {  # Cloud Run / Google Cloud region -> country code
    "northamerica-northeast1": "CA-QC",   # Montréal
    "northamerica-northeast2": "CA-OTHER",  # Toronto
}


class NotCompliant(Exception):
    """AI may not run for this feature on this deal. str() is the message to show."""

    def __init__(self, feature: str, reasons: list | None = None):
        self.feature, self.reasons = feature, reasons or []
        super().__init__(message(feature))


def message(feature: str) -> str:
    return f"AI compliance is required for {feature}."


def deals() -> list:
    return list(json.loads(REGISTRY.read_text(encoding="utf-8")).get("projects", {}))


def names() -> dict:
    """deal -> its name in projects.json ("Project Thermostat")."""
    return {k: v.get("name", k) for k, v in json.loads(REGISTRY.read_text(encoding="utf-8")).get("projects", {}).items()}


def _file() -> dict:
    return json.loads(DECLARATIONS.read_text(encoding="utf-8")) if DECLARATIONS.exists() else {"deals": {}}


def config(deal: str) -> dict:
    """The deal's declarations, or {} if it has none (then nothing is declared and the deal is not compliant)."""
    return (_file().get("deals") or {}).get(deal) or {}


def _text(v, n: int = 80) -> str:
    return " ".join(str(v).split())[:n] if isinstance(v, (str, int)) else ""


def _date(v) -> str:
    v = _text(v, 10)
    return v if len(v) == 10 and v[4] == "-" and v[7] == "-" and (v[:4] + v[5:7] + v[8:]).isdigit() else ""


def clean(cfg) -> dict:
    """A declaration as a reader set it on Settings, reduced to the settings the app knows, with known codes only.
    Anything else is dropped, so a proposed change can only ever hold valid settings."""
    cfg = cfg if isinstance(cfg, dict) else {}
    out = {}
    st = cfg.get("storage") if isinstance(cfg.get("storage"), dict) else {}
    st = {k: v for k, v in (("service", st.get("service")), ("country", st.get("country")))
          if v in (STORAGE_SERVICES if k == "service" else COUNTRIES)}
    if st:
        out["storage"] = st
    us = (cfg.get("users") or {}).get("countries") if isinstance(cfg.get("users"), dict) else None
    us = [c for c in dict.fromkeys(us if isinstance(us, list) else []) if c in COUNTRIES]
    if us:
        out["users"] = {"countries": us}
    for key, who in (("no_personal_information", "attested_by"), ("pia", "acknowledged_by")):
        v = cfg.get(key) if isinstance(cfg.get(key), dict) else {}
        name, on = _text(v.get(who)), _date(v.get("on"))
        if name or on:
            out[key] = {who: name, "on": on}
    t = cfg.get("data_tier") if isinstance(cfg.get("data_tier"), dict) else {}
    if t.get("tier") in DATA_TIERS:
        out["data_tier"] = {"tier": t["tier"], **({"note": _text(t.get("note"), 160)} if _text(t.get("note"), 160) else {})}
    return out


def describe(cfg: dict) -> list:
    """A deal's declarations in words, (setting, text) in Settings order: the static Settings screen shows exactly this
    (a test checks it), and the deployed app shows the same settings as dropdowns."""
    c = clean(cfg)
    st, na, pia, tier = c.get("storage", {}), c.get("no_personal_information"), c.get("pia"), c.get("data_tier")
    signed = lambda v, who: f"{v.get(who) or 'no name'} on {v.get('on') or 'no date'}"
    return [
        ("Storage service", STORAGE_SERVICES.get(st.get("service"), "Not declared")),
        ("Storage country", COUNTRIES.get(st.get("country"), "Not declared")),
        ("Buyer's users", " · ".join(COUNTRIES[u] for u in c.get("users", {}).get("countries", [])) or "Not declared"),
        ("Personal information", "None, attested by " + signed(na, "attested_by") if na else "Assumed to be held"),
        ("Privacy impact assessment", "Acknowledged by " + signed(pia, "acknowledged_by") if pia else "Not acknowledged"),
        ("Data tier", (DATA_TIERS[tier["tier"]] + (" · " + tier["note"] if tier.get("note") else "")) if tier else "Not declared"),
    ]


def proposed_file(deal: str, cfg: dict) -> str:
    """compliance.json as it would read with this deal's declarations replaced: the text a co-owner commits in the
    pull request. Same layout as the file in the repo, so the pull request shows only what changed."""
    data = _file()
    data.setdefault("deals", {})[deal] = clean(cfg)
    return dump(data)


def dump(data: dict) -> str:
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def edit_url() -> str:
    """GitHub's editor for the declarations file, where the proposed text is pasted and a pull request opened."""
    return f"https://github.com/{REPO}/edit/main/{FILE}"


def country_of_inference(place: str | None) -> str | None:
    """The country code for an inference jurisdiction ('CA-QC', 'CA-ON', 'CA', 'US'). Canada without a named province
    (a cross-Region profile) can include provinces outside Quebec, so it counts as outside Quebec."""
    if not place:
        return None
    if place == QUEBEC:
        return QUEBEC
    if place == "US":
        return "US"
    if place.startswith("CA"):
        return "CA-OTHER"
    return "OTHER"


def country_of_app(region: str | None = None) -> str | None:
    region = (region if region is not None else os.environ.get("APP_REGION", "")).strip().lower()
    if not region:
        return None
    if region in APP_REGIONS:
        return APP_REGIONS[region]
    return "US" if region.startswith("us-") else "OTHER"


def _known(code) -> bool:
    return code in COUNTRIES


def status(deal: str, inference_place: str | None, app_region: str | None = None, cfg: dict | None = None) -> dict:
    """Is AI compliant for this deal? Always returns a full picture; `needs` lists what is missing."""
    c = config(deal) if cfg is None else cfg
    needs, places = [], []
    na = c.get("no_personal_information") or {}
    personal = not (na.get("attested_by") and na.get("on"))

    st = c.get("storage") or {}
    if personal and st.get("service") not in STORAGE_SERVICES:
        needs.append("Storage service is not declared.")
    if personal and not _known(st.get("country")):
        needs.append("Storage country is not declared.")
    places.append({"place": "Storage", "service": STORAGE_SERVICES.get(st.get("service")),
                   "country": st.get("country") if _known(st.get("country")) else None})

    ucs = [u for u in (c.get("users") or {}).get("countries", []) if _known(u)]
    if personal and not ucs:
        needs.append("The buyer's user countries are not declared.")
    for u in ucs:
        places.append({"place": "Buyer's users", "service": None, "country": u})

    inf = country_of_inference(inference_place)
    if not inf:
        needs.append("AI model location is unknown: no model is configured, or its region cannot be stated.")
    places.append({"place": "AI model", "service": None, "country": inf})

    app = country_of_app(app_region)
    if not app:
        needs.append("App hosting country is not declared (APP_REGION).")
    places.append({"place": "App hosting", "service": HOSTING_SERVICE, "country": app})

    pia = c.get("pia") or {}
    pia_ok = bool(pia.get("acknowledged_by") and pia.get("on"))
    countries = {p["country"] for p in places if p["country"]}
    outside = bool(countries - {QUEBEC})
    if personal and outside and not pia_ok:
        needs.append("Part of the data is handled outside Quebec and the deal holds personal information: "
                     "the privacy impact assessment is not acknowledged.")
    if personal and countries - set(RULED):
        needs.append("A place is in a country the app has no rule for. Ask counsel before turning AI on.")

    return {"deal": deal, "name": names().get(deal, deal), "declared": clean(c),
            "compliant": not needs, "needs": needs, "places": places,
            "personal_information": personal, "outside_quebec": outside,
            "pia": {"acknowledged_by": pia.get("acknowledged_by"), "on": pia.get("on")} if pia_ok else None}


def status_all(inference_place: str | None, app_region: str | None = None) -> list:
    return [status(d, inference_place, app_region) for d in deals()]


def require(deal: str, feature: str, inference_place: str | None, app_region: str | None = None) -> dict:
    """Raise NotCompliant('AI compliance is required for <feature>.') unless the deal is compliant."""
    s = status(deal, inference_place, app_region)
    if not s["compliant"]:
        raise NotCompliant(feature, s["needs"])
    return s
