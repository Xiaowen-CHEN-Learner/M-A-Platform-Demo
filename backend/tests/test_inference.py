"""Run: python backend/tests/test_inference.py"""
import asyncio, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import inference as I

ANALYSIS = {"deals": [{"deal": "thermostat"}, {"deal": "intermission"}], "findings": [
    {"text": "8 of 50 thermostat comparables are platforms.", "support": "8/50", "records": ["thermostat:CO-01"], "label": "requires_verification"},
    {"text": "2 of 9 intermission comparables are platforms.", "support": "2/8", "records": ["intermission:INT-05"], "label": "requires_verification"},
    {"text": "intermission: the target offers 'dine-in', which only 2 of 9 comparables list.", "support": "2/9", "records": ["D-INT"], "label": "requires_verification"},
    {"text": "8 firms sit in both the intermission and thermostat peer sets.", "support": "8 shared entities", "records": ["E-027", "E-028"], "label": "requires_verification"},
]}


def cfg(**k):
    base = {"provider": "", "region": "", "model": "", "project": "", "residency": ""}
    base.update(k); return base


def test_off_and_unknown():
    assert not I.status(cfg())["enabled"]
    assert not I.status(cfg(provider="vertex", region="global", model="claude-x"))["enabled"]  # global routing refused
    assert not I.status(cfg(provider="bedrock", region="ca-central-1", model="us.anthropic.claude-x"))["enabled"]  # cross-region profile
    assert not I.status(cfg(provider="vertex", region="mars-1", model="claude-x"))["enabled"]
    # Canadian region, model not documented as processed there: refused
    assert not I.status(cfg(provider="bedrock", region="ca-central-1", model="anthropic.claude-opus-5"))["enabled"]
    assert not I.status(cfg(provider="vertex", region="northamerica-northeast1", model="claude-sonnet-5-5"))["enabled"]
    assert not I.status(cfg(provider="vertex", region="northamerica-northeast1", model="gemini-4-argon"))["enabled"]
    assert I.status(cfg(provider="vertex", region="northamerica-northeast1", model="gemini-3.8-flash"))["jurisdiction"] == "CA-QC"
    assert I.status(cfg(provider="vertex", region="northamerica-northeast1", model="gemini-3.5-flash"))["jurisdiction"] == "CA-QC"
    # documented in-Canada options
    assert I.status(cfg(provider="vertex", region="northamerica-northeast1", model="gemini-2.5-pro"))["jurisdiction"] == "CA-QC"
    assert I.status(cfg(provider="bedrock", region="ca-central-1", model="ca.anthropic.claude-haiku-5-5"))["jurisdiction"] == "CA"
    assert not I.status(cfg(provider="bedrock", region="us-east-1", model="ca.anthropic.claude-haiku-5-5"))["enabled"]
    assert I.status(cfg(provider="bedrock", region="ca-central-1", model="ca.anthropic.claude-sonnet-5-5"))["jurisdiction"] == "CA"
    assert not I.status(cfg(provider="bedrock", region="ca-central-1", model="us.anthropic.claude-opus-5-5"))["enabled"]
    assert I.status(cfg(provider="anthropic", model="claude-x"))["jurisdiction"] == "US"


def test_residency_fail_closed():
    res = I.residency(cfg())
    assert res == {}  # no deal is allowed by default; compliance.status decides which deals may use AI
    res = {"intermission": {"US", "CA"}}
    send, held = I.select(ANALYSIS["findings"], {"thermostat", "intermission"}, "US", res)
    assert [f["text"][:4] for f in send] == ["2 of", "inte"]  # thermostat has no entry: its findings stay home
    assert {h["id"] for h in held} == {"F01", "F04"}
    res = {**res, **I.residency(cfg(residency="thermostat=CA-QC"))}
    send, _ = I.select(ANALYSIS["findings"], {"thermostat", "intermission"}, "CA-QC", res)
    assert len(send) == 4
    send, _ = I.select(ANALYSIS["findings"], {"thermostat", "intermission"}, "CA-ON", res)
    assert len(send) == 2  # Quebec-only deal may not go to Toronto


def test_grounding():
    send = [{"id": "F01", "text": "8 of 50 thermostat comparables are platforms.", "support": "8/50", "label": "", "basis": ""}]
    raw = json.dumps({"sentences": [
        {"text": "Eight of 50 Thermostat peers are platforms (8 of 50).", "cites": ["F01"]},
        {"text": "The target is worth 12 million.", "cites": ["F01"]},
        {"text": "Consolidation is high.", "cites": []},
        {"text": "Something.", "cites": ["F99"]}]})
    kept, rej = I.check("Here you go: " + raw, send)
    assert len(kept) == 1 and kept[0]["label"] == "requires_verification"
    assert {r["reason"].split(":")[0] for r in rej} == {"numbers not in the cited findings", "cites no finding from the request"}
    assert I.check("not json", send)[0] == []


def test_summarise_with_stand_in_model():
    async def fake(c, prompt):
        assert "thermostat comparables" not in prompt  # withheld finding never reaches the model
        return json.dumps({"sentences": [{"text": "2 of 9 Intermission peers are platforms.", "cites": ["F02"]}]})
    from app import compliance
    old, pia = compliance.config, {"acknowledged_by": "DL", "on": "2026-12-08"}
    compliance.config = lambda d: {"storage": {"service": "microsoft-365", "country": "US"}, "users": {"countries": ["US"]}, "pia": pia} if d == "intermission" else {}
    os.environ["APP_REGION"] = "us-east4"
    try:
        out = asyncio.run(I.summarise(ANALYSIS, cfg(provider="anthropic", model="claude-x"), call=fake))
    finally:
        compliance.config = old; os.environ.pop("APP_REGION", None)
    assert out["jurisdiction"] == "US" and len(out["sentences"]) == 1 and len(out["withheld"]) == 2
    try:
        asyncio.run(I.summarise(ANALYSIS, cfg(), call=fake)); assert False
    except I.Refused:
        pass


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v(); print("ok", k)
