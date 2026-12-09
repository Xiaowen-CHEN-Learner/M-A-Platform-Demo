"""Run: python -m pytest backend/tests -q  (or python backend/tests/test_catalog.py)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import catalog as C

SHEET = C.SHEET


def f(name, mime=SHEET, mod="2026-11-20T00:00:00Z", desc="", fid=None):
    return {"id": fid or name, "name": name, "mimeType": mime, "modifiedTime": mod, "description": desc,
            "webViewLink": "https://x/" + name}


def test_project_from_name():
    assert C.project_of("MNA_Data_ProjectThermostatPriceScenarios_draft_v07_XC") == "thermostat"
    assert C.project_of("Project_Thermostat_Setup.mp4") == "thermostat"
    assert C.project_of("MNA_Data_AcquisitionModel_review_v02_MK") is None  # the template belongs to no project
    assert C.project_of("MNA_Data_ProjectIntermissionComparables_draft_v01_JM") == "intermission"  # new deal, no code
    assert C.project_of("ProjectTeamMemberIntroPrompt") is None
    assert C.project_of("Team_Change_Log_M&A_Project") is None
    assert C.project_of("random.pdf", "project: Thermostat; screens: Legal") == "thermostat"
    assert C.project_of("M&A Project First Chat Notes.docx") is None
    assert C.project_of("MNA_Data_PeerAttributeSheet_draft_v01_MK") == "thermostat"
    assert C.project_of("MNA_Memo_ClientQuestionDataResidency_draft_v01_MK") == "all"


def test_screens_from_topic_and_tags():
    s = C.screens_of("MNA_Data_ProjectThermostatPriceScenarios_draft_v07_XC", "thermostat")
    assert s[:2] == ["Model", "Dashboard"] and "Documents" in s
    assert "Financials" in C.screens_of("MNA_Data_ProjectThermostatFinancialsTieOut_draft_v01_BB", "thermostat")
    assert C.screens_of("MNA_Data_ProjectThermostatComparables_draft_v01_MK", "thermostat")[0] == "Comparables"
    assert C.screens_of("Project_Thermostat_Setup.mp4", "thermostat") == ["Documents"]
    assert C.screens_of("x.pdf", "thermostat", "screens: Legal, workforce") == ["Legal", "Workforce", "Documents"]
    assert "Legal" in C.screens_of("MNA_Memo_ProjectThermostatPrivacyResidency_draft_v01_MK", "thermostat")


def test_series_and_current():
    assert C.series_of("MNA_Data_ProjectThermostatPriceScenarios_draft_v07_XC") == ("MNA_Data_ProjectThermostatPriceScenarios", 7)
    assert C.series_of("MNA_Data_AcquisitionModel_review_v02_MK") == ("MNA_Data_AcquisitionModel", 2)
    assert C.series_of("MNA_Data_ProjectThermostatFinancials_draft_v01_MK.xlsx")[0] == "MNA_Data_ProjectThermostatFinancials"
    files = [C.classify(f(f"MNA_Data_ProjectThermostatPriceScenarios_draft_v0{i}_XC")) for i in range(1, 8)]
    files.append(C.classify(f("MNA_Data_ProjectThermostatFinancials_draft_v01_MK.xlsx", C.XLSX)))
    files.append(C.classify(f("MNA_Data_ProjectThermostatFinancials_draft_v01_MK")))
    cur = C.current(files)
    names = sorted(e["name"] for e in cur)
    assert names == ["MNA_Data_ProjectThermostatFinancials_draft_v01_MK", "MNA_Data_ProjectThermostatPriceScenarios_draft_v07_XC"]
    assert sum(e["superseded"] for e in files) == 7


def test_screen_lookup_and_workbooks():
    entries = [C.classify(x) for x in [
        f("MNA_Data_ProjectThermostatPriceScenarios_draft_v07_XC", mod="2026-11-19"),
        f("MNA_Data_ProjectThermostatFinancials_draft_v01_MK", mod="2026-11-10"),
        f("MNA_Data_ProjectThermostatComparables_draft_v01_MK", mod="2026-11-10"),
        f("Project Thermostat_Financials.pdf", "application/pdf", "2026-11-09"),
        f("MNA_Data_ProjectIntermissionFinancials_draft_v01_JM", mod="2026-11-25"),
        f("MNA_Memo_ClientQuestionDataResidency_draft_v01_MK", "application/vnd.google-apps.document", "2026-11-12"),
    ]]
    assert [e["name"] for e in C.for_screen(entries, "Legal", "thermostat")] == ["MNA_Memo_ClientQuestionDataResidency_draft_v01_MK"]
    assert [e["name"] for e in C.for_screen(entries, "Legal", "intermission")] == ["MNA_Memo_ClientQuestionDataResidency_draft_v01_MK"]
    fin = [e["name"] for e in C.for_screen(entries, "Financials", "thermostat")]
    assert fin == ["MNA_Data_ProjectThermostatFinancials_draft_v01_MK", "Project Thermostat_Financials.pdf"]
    assert [e["name"] for e in C.workbooks_for(entries, "Main", "thermostat")][0] in (
        "MNA_Data_ProjectThermostatFinancials_draft_v01_MK", "MNA_Data_ProjectThermostatPriceScenarios_draft_v07_XC")
    assert [e["name"] for e in C.for_screen(entries, "Financials", "intermission")] == ["MNA_Data_ProjectIntermissionFinancials_draft_v01_JM"]
    assert {p["key"] for p in C.projects(entries)} == {"thermostat", "intermission"}
    assert C.project_for_screen("Model") == "thermostat"
    assert C.project_for_screen("Model", "intermission") == "intermission"


def test_appendix_questions_screen_takes_its_workbooks_from_descriptions():
    """Questions to ask (appendix) draws on the price workbook and the DCF and LBO model; both say so in their Drive description.
    No topic word ties a file to that screen, so the four-workbook search never loses those two behind the data packs."""
    d10 = "project: thermostat; screens: Model, Dashboard, Main, HowItWorks, Financials, Questions\nPrice and scenarios workpaper v10"
    d03 = "project: thermostat; screens: Documents, Financials, Model, Dashboard, Main, HowItWorks, Questions\nDCF and LBO model"
    entries = [C.classify(x) for x in [
        f("MNA_Data_ProjectThermostatPriceScenarios_draft_v10_XC", mod="2026-12-05", desc=d10),
        f("MNA_Data_ProjectThermostatPriceScenarios_draft_v09_XC", mod="2026-12-05", desc=d10.replace(", Questions", "")),
        f("MNA_Data_ProjectThermostatValuationFY2026_draft_v03_XC", mod="2026-12-05", desc=d03),
        f("MNA_Data_ProjectThermostatFinancials_draft_v01_MK", mod="2026-11-10"),
        f("MNA_Data_ProjectThermostatFinancialsFY2026_draft_v01_MK", mod="2026-11-30"),
        f("MNA_Data_ProjectThermostatForecast_draft_v02_XC", mod="2026-11-12"),
    ]]
    assert [e["name"] for e in C.workbooks_for(entries, "Questions", "thermostat")] == [
        "MNA_Data_ProjectThermostatPriceScenarios_draft_v10_XC", "MNA_Data_ProjectThermostatValuationFY2026_draft_v03_XC"]
    assert C.workbooks_for(entries, "Model", "thermostat")[0]["name"] == "MNA_Data_ProjectThermostatPriceScenarios_draft_v10_XC"
    assert C.screens_of("x.xlsx", "thermostat", "screens: questions") == ["Questions", "Documents"]
    assert "Questions" not in C.screens_of("MNA_Data_ProjectThermostatFinancials_draft_v01_MK", "thermostat")


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v(); print("ok", k)
