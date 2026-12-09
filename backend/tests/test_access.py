"""Roles (G1b; Administrator, Super user, User since action-plan item G6) tests. Run: python backend/tests/test_access.py   (or: pytest backend/tests)

No network: group lookups are a stand-in.
"""
import asyncio, os, pathlib, sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pytest

from app import access


@pytest.fixture(autouse=True)
def role_domain():
    """The role domain for these tests only; other test files run with roles switched off."""
    saved = {k: os.environ.get(k) for k in ("ACCESS_GROUP_DOMAIN", "ACCESS_ROLE_GROUP")}
    os.environ["ACCESS_GROUP_DOMAIN"] = "example.com"
    os.environ.pop("ACCESS_ROLE_GROUP", None)
    yield
    for k, v in saved.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
from app.access import Grants, can_view, can_open_file

ROOT = pathlib.Path(__file__).resolve().parents[2]
SUPER = Grants(roles=frozenset({"superuser"}))
USER = Grants(roles=frozenset({"user"}))
OWNER = Grants(admin=True)  # an administrator
NOBODY = Grants()


def test_every_screen_has_a_rule():
    """Every screen, in screens/ and in each project pack, needs a rule in access.SCREENS; a new one without a rule
    is refused (fail closed) and this test says so."""
    dirs = [ROOT / "screens", *sorted((ROOT / "projects").glob("*/screens"))]
    names = {p.name[: -len(".dc.html")] for d in dirs for p in d.glob("*.dc.html")}
    assert names, "no screens found"
    missing = names - set(access.SCREENS)
    assert not missing, f"screens with no access rule: {sorted(missing)}"


def test_unknown_screen_is_refused_except_to_administrators():
    for g in (SUPER, USER):
        assert not can_view(g, "BrandNewScreen")
    assert can_view(OWNER, "BrandNewScreen")


def test_super_user_and_user_see_deal_screens():  # incl. Comparables, Workforce, Leadership
    for g in (SUPER, USER):
        for s in ("Main", "Dashboard", "Financials", "Comparables", "Workforce", "Leadership", "Legal", "Evidence",
                  "Projects", "Repository", "Sources", "QA"):
            assert can_view(g, s), s
        assert can_open_file(g, "thermostat") and can_open_file(g, "intermission")


def test_internal_screens_are_administrators_only():
    for s in ("Questions", "Requests", "Ask", "Approvals", "Settings", "Templates"):
        assert not can_view(SUPER, s) and not can_view(USER, s), s
        assert can_view(OWNER, s), s


def test_files_tied_to_no_deal_are_administrators_only():
    for deal in (None, "", "all"):
        assert not can_open_file(SUPER, deal) and not can_open_file(USER, deal)
        assert can_open_file(OWNER, deal)


def test_signed_in_without_a_role_sees_nothing():
    assert not any(can_view(NOBODY, s) for s in access.SCREENS)
    assert not NOBODY.any and NOBODY.name == "" and not NOBODY.can_model


def test_administrator_sees_everything():
    assert all(can_view(OWNER, s, d) for s in access.SCREENS for d in ("thermostat", None))


def test_only_administrators_and_super_users_can_model():
    assert OWNER.can_model and SUPER.can_model
    assert not USER.can_model and not NOBODY.can_model
    assert [OWNER.name, SUPER.name, USER.name] == ["administrator", "superuser", "user"]


def test_two_roles_give_the_wider_access():
    g = Grants(roles=frozenset({"superuser", "user"}))
    assert g.can_model and g.name == "superuser" and can_view(g, "Main")
    both = Grants(admin=True, roles=frozenset({"user"}))
    assert both.name == "administrator" and can_view(both, "Questions")


def test_microsoft_roles():
    assert access.from_ms_roles(["SuperUser", "Auditor", "Thermostat.Client"]) == SUPER
    assert access.from_ms_roles(["User"]) == USER
    assert access.from_ms_roles(["Administrator"]).admin
    assert access.from_ms_roles(["Admin", "Owner"]) == NOBODY


def test_old_microsoft_role_names_still_count():
    assert access.from_ms_roles(["CoOwner"]).admin and access.from_ms_roles(["Team"]).admin
    assert access.from_ms_roles(["Client"]) == SUPER
    assert access.from_ms_roles(["Adviser"]) == USER


def test_google_role_groups():
    members = {("mna-superuser@example.com", "s@x.com"), ("mna-administrator@example.com", "a@x.com"),
               ("mna-user@example.com", "u@x.com")}
    asked = []

    async def is_member(group, email):
        asked.append(group)
        return (group, email) in members

    assert asyncio.run(access.from_google("s@x.com", is_member)) == SUPER
    assert asyncio.run(access.from_google("u@x.com", is_member)) == USER
    assert asyncio.run(access.from_google("a@x.com", is_member)).admin
    assert asyncio.run(access.from_google("nobody@x.com", is_member)) == NOBODY
    assert set(asked) == {"mna-administrator@example.com", "mna-superuser@example.com", "mna-user@example.com",
                          "mna-coowner@example.com", "mna-team@example.com", "mna-client@example.com",
                          "mna-adviser@example.com"}  # the three role groups, then the old four


def test_old_google_groups_still_count_until_people_are_moved():
    members = {("mna-coowner@example.com", "o@x.com"), ("mna-team@example.com", "t@x.com"),
               ("mna-client@example.com", "c@x.com"), ("mna-adviser@example.com", "v@x.com")}

    async def is_member(group, email):
        return (group, email) in members

    assert asyncio.run(access.from_google("o@x.com", is_member)).admin
    assert asyncio.run(access.from_google("t@x.com", is_member)).admin
    assert asyncio.run(access.from_google("c@x.com", is_member)) == SUPER
    assert asyncio.run(access.from_google("v@x.com", is_member)) == USER


def test_a_missing_role_group_has_no_members_but_all_missing_refuses():
    async def new_groups_missing(group, email):
        if group.split("@")[0] in ("mna-administrator", "mna-superuser", "mna-user"):
            return None
        return (group, email) == ("mna-client@example.com", "c@x.com")

    assert asyncio.run(access.from_google("c@x.com", new_groups_missing)) == SUPER
    assert asyncio.run(access.from_google("nobody@x.com", new_groups_missing)) == NOBODY  # nobody is not an error

    async def all_missing(group, email):
        return None

    try:
        asyncio.run(access.from_google("c@x.com", all_missing))
    except access.NoRoleGroup:
        pass
    else:
        raise AssertionError("no readable group must refuse, not grant or deny")


def test_google_lookup_failure_is_not_a_quiet_no():
    async def broken(group, email):
        raise RuntimeError("Cloud Identity unavailable")

    try:
        asyncio.run(access.from_google("c@x.com", broken))
    except RuntimeError:
        pass
    else:
        raise AssertionError("an outage must not turn into 'no access' or 'access'")


def test_no_group_domain_means_no_roles():
    os.environ["ACCESS_GROUP_DOMAIN"] = ""
    try:
        assert access.role_group("superuser") == ""

        async def yes(group, email):
            return True
        assert asyncio.run(access.from_google("c@x.com", yes)) == NOBODY
    finally:
        os.environ["ACCESS_GROUP_DOMAIN"] = "example.com"


def test_session_round_trip():
    g = Grants(True, frozenset({"superuser", "user"}))
    assert g.as_list() == ["administrator", "superuser", "user"]
    assert Grants.from_list(g.as_list()) == g
    assert Grants.from_list(["owner", "thermostat.client"]) == NOBODY


def test_a_session_cookie_written_before_the_rename_still_reads():
    assert Grants.from_list(["coowner", "client", "team"]) == Grants(True, frozenset({"superuser"}))
    assert Grants.from_list(["adviser"]) == USER


if __name__ == "__main__":
    os.environ["ACCESS_GROUP_DOMAIN"] = "example.com"
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
