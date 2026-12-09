"""Model gateway: write plain-English summaries of repository findings with whichever model the deployment names.

The provider and region are settings, not code, so inference can move from the US to Canada by changing an
environment variable and redeploying. Three rules hold for every provider:

1. **Compliance and residency, fail closed.** A finding is sent only if every deal it touches is AI compliant
   (backend/app/compliance.py: where its storage, users, app and this model sit, and the privacy impact assessment
   where the law needs one) and allows the jurisdiction of the configured provider and region. No deal is exempt.
   Unknown provider, unknown region, global or cross-region routing, or a deal that is not compliant: nothing is sent.
2. **Minimum data.** Only computed findings go out (codes, entity ids, counts, labels, the finding text). Never
   documents, names, Drive files or rows.
3. **Grounded output.** The model must return sentences that each cite finding ids from the request. A sentence with
   no valid citation, or with a number that is not in the findings it cites, is rejected and not shown.

Off by default: with INFERENCE_PROVIDER unset nothing is called and the app works as before.

Settings (environment; secrets from Secret Manager, never the repo):
  INFERENCE_PROVIDER   anthropic | vertex | bedrock           (unset = off)
  INFERENCE_REGION     e.g. us-east5, northamerica-northeast1, ca-central-1
  INFERENCE_MODEL      the provider's model id
  INFERENCE_PROJECT    Google Cloud project (vertex)
  INFERENCE_RESIDENCY  optional, narrows a deal further: allowed jurisdictions, e.g. "thermostat=CA-QC". Never widens it.
  ANTHROPIC_API_KEY    (anthropic)   BEDROCK_API_KEY (bedrock bearer key)   vertex uses the service account
"""
from __future__ import annotations

import json
import os
import re

import httpx

from . import compliance

# Region -> jurisdiction. Only single-region endpoints are listed; anything else is unknown and refused.
REGIONS = {
    "anthropic": {"us": "US"},  # first-party API: processing in the US
    "vertex": {
        "northamerica-northeast1": "CA-QC",  # Montréal
        "northamerica-northeast2": "CA-ON",  # Toronto
        "us-east5": "US", "us-east4": "US", "us-central1": "US", "us-west1": "US", "us-south1": "US",
    },
    "bedrock": {"ca-central-1": "CA-QC", "ca-west-1": "CA-AB", "us-east-1": "US", "us-east-2": "US", "us-west-2": "US"},
}
# Canadian processing is only claimed for models the provider documents as processed there (checked 27 Nov 2026).
# A Canadian region with any other model is refused, because the endpoint alone does not guarantee where ML
# processing happens. Update by pull request when providers change.
#  - Vertex AI, Montréal: in-region ML processing is documented for Gemini 3.8 Flash (GA in Montréal 9 Nov 2026),
#    Gemini 3.5 Flash, the Gemini 2.5 family and Gemini 2.0 Flash. Gemini 4 (Argon, Carbon) is us/eu only. No Claude
#    model has a Canadian endpoint on Vertex (current Claude models need global, us or eu).
#  - Bedrock: no current Claude model runs In-Region in ca-central-1. Claude Sonnet 5.5 and Haiku 5.5 have Canada
#    cross-Region profiles (ca.anthropic.claude-sonnet-5-5, ca.anthropic.claude-haiku-5-5) that stay between
#    ca-central-1 (Montréal) and ca-west-1 (Calgary): Canada, but not Quebec-only. Opus 5.5 has no ca. profile.
CANADA_MODELS = {
    ("vertex", "northamerica-northeast1"): {"gemini-3.8-flash", "gemini-3.5-flash", "gemini-2.5-pro", "gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"},
}
CANADA_PROFILES = {"bedrock": ("ca.", "CA", {"claude-haiku-5-5", "claude-sonnet-5-5"})}  # prefix, jurisdiction, model families allowed
MAX_FINDINGS = 40
NUM_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")


class Refused(Exception):
    """Inference not allowed or not configured; the reason is safe to show."""


def config() -> dict:
    return {k: os.environ.get(v, "").strip() for k, v in {
        "provider": "INFERENCE_PROVIDER", "region": "INFERENCE_REGION", "model": "INFERENCE_MODEL",
        "project": "INFERENCE_PROJECT", "residency": "INFERENCE_RESIDENCY"}.items()}


def jurisdiction(cfg: dict) -> str | None:
    """Where this provider/region/model processes data, or None if that cannot be stated."""
    p, region, model = cfg.get("provider", "").lower(), cfg.get("region", "").lower(), cfg.get("model", "")
    if p not in REGIONS:
        return None
    if p in CANADA_PROFILES and model.startswith(CANADA_PROFILES[p][0]):
        prefix, place, fams = CANADA_PROFILES[p]
        ok = region.startswith("ca-") and any(f in model for f in fams)
        return place if ok else None  # Canada cross-Region profile: Canada, not one province
    if p == "bedrock" and re.match(r"^[a-z]{2,6}\.", model):
        return None  # any other cross-region inference profile routes outside the named region
    if region in ("global", "us", "eu") and p == "vertex":
        return None  # global or multi-region endpoint: no single jurisdiction
    place = REGIONS[p].get(region if p != "anthropic" else "us")
    if place and place.startswith("CA") and not any(m == model or model.startswith(m + "@") or model.startswith(m + "-0")
                                                   for m in CANADA_MODELS.get((p, region), set())):
        return None  # Canadian region, but this model is not documented as processed there
    return place


def residency(cfg: dict) -> dict:
    """Optional per-deal narrowing from INFERENCE_RESIDENCY. A deal with no entry here is not restricted by it;
    whether AI may run on the deal at all is decided by compliance.status."""
    out: dict = {}
    for part in (cfg.get("residency") or "").split(";"):
        if "=" in part:
            deal, places = part.split("=", 1)
            out[deal.strip().lower()] = {p.strip().upper() for p in places.split(",") if p.strip()}
    return out


def allowed(place: str, allow: set) -> bool:
    """'CA-QC' satisfies an allow-list holding 'CA-QC' or 'CA'; 'US' only 'US'."""
    return place in allow or place.split("-")[0] in allow


def status(cfg: dict | None = None) -> dict:
    cfg = cfg or config()
    if not cfg["provider"]:
        return {"enabled": False, "reason": "Inference is off (no provider configured)."}
    place = jurisdiction(cfg)
    if not place:
        return {"enabled": False, "reason": f"Provider {cfg['provider']} in region {cfg['region'] or '(none)'} "
                "with model {m} has no single known jurisdiction; refusing.".format(m=cfg['model'] or '(none)')}
    if not cfg["model"]:
        return {"enabled": False, "reason": "No model configured."}
    res = residency(cfg)
    ok = sorted(d for d in compliance.deals()
                if compliance.status(d, place)["compliant"] and allowed(place, res.get(d, {place})))
    return {"enabled": True, "provider": cfg["provider"], "region": cfg["region"], "model": cfg["model"],
            "jurisdiction": place, "deals_allowed": ok}


def finding_deals(f: dict, known: set) -> set:
    """Deals a finding rests on, from its record ids ('thermostat:CA-01', 'D-SPR', 'thermostat')."""
    deals = set()
    code_map = {"D-SPR": "thermostat", "D-INT": "intermission"}
    for r in f.get("records", []):
        r = str(r)
        head = r.split(":", 1)[0].lower()
        if head in known:
            deals.add(head)
        elif r in code_map:
            deals.add(code_map[r])
        elif r.startswith("E-"):
            deals.add("*entity*")  # an entity id alone: treat as touching every deal that lists it
    for d in known:
        if re.search(rf"\b{re.escape(d)}\b", f.get("text", "").lower()):
            deals.add(d)
    return deals


def select(findings: list, deals_known: set, place: str, res: dict, why: dict | None = None) -> tuple[list, list]:
    """Split findings into (sendable with ids, withheld with reasons). Fail closed on anything unclear.
    `res` maps each deal to the jurisdictions it allows (a deal missing from it allows none); `why` gives a deal's
    own reason when it is blocked (for example that it is not AI compliant)."""
    why = why or {}
    send, held = [], []
    for i, f in enumerate(findings):
        fid = f"F{i + 1:02d}"
        deals = finding_deals(f, deals_known)
        if "*entity*" in deals:
            deals = (deals - {"*entity*"}) | deals_known
        blocked = sorted(d for d in deals if not allowed(place, res.get(d, set())))
        if not deals:
            held.append({"id": fid, "reason": "cannot tell which deals it rests on"})
        elif blocked:
            held.append({"id": fid, "reason": "; ".join(why.get(d, f"{d} data may not be processed in {place}") for d in blocked)})
        else:
            send.append({"id": fid, "text": f["text"], "support": f.get("support", ""), "label": f.get("label", ""),
                         "basis": f.get("basis", "")})
    return send[:MAX_FINDINGS], held


PROMPT = """You write short plain-English summaries for an M&A diligence team.
Use ONLY the findings below. Do not add facts, names, numbers or advice that are not in them.
Every sentence must cite the ids of the findings it rests on.
Keep each finding's caution: these are leads that require verification, not conclusions.
Write 3 to 6 sentences, most important first. Plain words, no jargon.

Return only JSON: {"sentences": [{"text": "...", "cites": ["F01", "F03"]}]}

Findings:
"""


def build_prompt(send: list) -> str:
    return PROMPT + json.dumps(send, ensure_ascii=False, indent=1)


def _numbers(s: str) -> set:
    return {n.replace(",", "").rstrip(".") for n in NUM_RE.findall(s or "")}


def check(raw: str, send: list) -> tuple[list, list]:
    """Parse the model's JSON and keep only grounded sentences. Returns (kept, rejected with reasons)."""
    by_id = {f["id"]: f for f in send}
    m = re.search(r"\{.*\}", raw or "", re.S)
    try:
        data = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return [], [{"text": (raw or "")[:200], "reason": "not valid JSON"}]
    kept, rejected = [], []
    for s in data.get("sentences", []) if isinstance(data, dict) else []:
        text, cites = str(s.get("text", "")).strip(), [str(c) for c in s.get("cites", []) if str(c) in by_id]
        if not text:
            continue
        if not cites:
            rejected.append({"text": text, "reason": "cites no finding from the request"})
            continue
        allowed_nums = set().union(*(_numbers(by_id[c]["text"] + " " + by_id[c]["support"]) | {c[1:].lstrip("0")} for c in cites))
        extra = sorted(n for n in _numbers(text) if n not in allowed_nums)
        if extra:
            rejected.append({"text": text, "reason": f"numbers not in the cited findings: {', '.join(extra)}"})
            continue
        kept.append({"text": text, "cites": cites, "label": "requires_verification"})
    return kept, rejected


# ---------- providers: one call each, same input and output ----------

async def _anthropic(cfg: dict, prompt: str) -> str:
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        raise Refused("ANTHROPIC_API_KEY is not set.")
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.post("https://api.anthropic.com/v1/messages", headers={
            "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": cfg["model"], "max_tokens": 1200, "messages": [{"role": "user", "content": prompt}]})
    r.raise_for_status()
    return "".join(b.get("text", "") for b in r.json().get("content", []))


async def _google_token() -> str:
    """Access token of the Cloud Run service account (metadata server). No key file anywhere."""
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get("http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token",
                        headers={"Metadata-Flavor": "Google"})
    r.raise_for_status()
    return r.json()["access_token"]


async def _vertex(cfg: dict, prompt: str) -> str:
    region, project, model = cfg["region"], cfg["project"], cfg["model"]
    if not project:
        raise Refused("INFERENCE_PROJECT is not set.")
    base = f"https://{region}-aiplatform.googleapis.com/v1/projects/{project}/locations/{region}/publishers"
    token = await _google_token()
    async with httpx.AsyncClient(timeout=60) as c:
        if model.startswith("claude"):
            r = await c.post(f"{base}/anthropic/models/{model}:rawPredict", headers={"Authorization": f"Bearer {token}"},
                             json={"anthropic_version": "vertex-2023-10-16", "max_tokens": 1200,
                                   "messages": [{"role": "user", "content": prompt}]})
            r.raise_for_status()
            return "".join(b.get("text", "") for b in r.json().get("content", []))
        r = await c.post(f"{base}/google/models/{model}:generateContent", headers={"Authorization": f"Bearer {token}"},
                         json={"contents": [{"role": "user", "parts": [{"text": prompt}]}]})
        r.raise_for_status()
        parts = r.json().get("candidates", [{}])[0].get("content", {}).get("parts", [])
        return "".join(p.get("text", "") for p in parts)


async def _bedrock(cfg: dict, prompt: str) -> str:
    key = os.environ.get("BEDROCK_API_KEY", "")
    if not key:
        raise Refused("BEDROCK_API_KEY is not set.")
    url = f"https://bedrock-runtime.{cfg['region']}.amazonaws.com/model/{cfg['model']}/converse"
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.post(url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                         json={"messages": [{"role": "user", "content": [{"text": prompt}]}],
                               "inferenceConfig": {"maxTokens": 1200}})
    r.raise_for_status()
    blocks = r.json().get("output", {}).get("message", {}).get("content", [])
    return "".join(b.get("text", "") for b in blocks)


PROVIDERS = {"anthropic": _anthropic, "vertex": _vertex, "bedrock": _bedrock}


async def summarise(analysis: dict, cfg: dict | None = None, call=None) -> dict:
    """Summary of repository findings under the residency rules. `call` lets tests stand in for the provider."""
    cfg = cfg or config()
    st = status(cfg)
    if not st["enabled"]:
        raise Refused(st["reason"])
    place = st["jurisdiction"]
    deals = {d["deal"] for d in analysis.get("deals", [])}
    narrow, res, why = residency(cfg), {}, {}
    for d in deals:
        cs = compliance.status(d, place)
        if cs["compliant"]:
            res[d] = narrow.get(d, {place})
        else:
            res[d], why[d] = set(), f"{d}: {compliance.message('the repository summary')}"
    if deals and not any(res.values()):
        raise Refused(compliance.message("the repository summary"))
    send, held = select(analysis.get("findings", []) + analysis.get("worth_a_look", []), deals, place, res, why)  # the same residency and citation rules apply to the Worth a look candidates
    if not send:
        return {**st, "sentences": [], "rejected": [], "sent": [], "withheld": held,
                "note": "No finding may be sent to this provider under the residency rules."}
    raw = await (call or PROVIDERS[cfg["provider"].lower()])(cfg, build_prompt(send))
    kept, rejected = check(raw, send)
    return {**st, "sentences": kept, "rejected": rejected, "sent": [f["id"] for f in send], "withheld": held,
            "findings": {f["id"]: f["text"] for f in send}}
