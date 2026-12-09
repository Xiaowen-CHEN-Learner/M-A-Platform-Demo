"""Roles: what each signed-in person may see and do. Decides only; does no I/O itself.

Three roles that work for any organisation, so the app stays portable.

* Administrator: everything, including settings and the team's internal screens.
* Super user: does modeling (moves the dashboard inputs and the client's price, downloads their own case).
* User: view only. Nothing moves. An adviser is set up as a User.

Roles are kept outside the code, so a hand-over changes memberships and settings, never code:

* Google sign-in: security groups mna-administrator@, mna-superuser@, mna-user@ in ACCESS_GROUP_DOMAIN
  (name pattern ACCESS_ROLE_GROUP).
* Microsoft sign-in: app roles "Administrator", "SuperUser", "User" in the signed token, given by each
  organisation's Entra admin.
* Until people are moved over, the old names still count: mna-coowner@ and mna-team@ (CoOwner, Team) are
  Administrators, mna-client@ (Client) is a Super user, mna-adviser@ (Adviser) is a User. Retire them after the move.

Rules:
* Every role sees every deal (no per-project assignment; that comes if a second real deal with different people
  needs it). The team's internal screens are for Administrators only.
* A person in two roles gets the wider access. Signed in with no role: nothing.
* Files tied to no deal (client-wide memos): Administrators only.
* A screen with no rule here is refused to everyone but Administrators (fail closed).
* Everyone stays read-only until gate P1 closes. The Auditor role (audit log) is checked separately, in main.py.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Awaitable, Callable, Iterable

ADMIN, SUPER, USER = "administrator", "superuser", "user"
ROLES = (SUPER, USER)  # administrator is separate: it is allowed everything
ROLE_LABEL = {ADMIN: "Administrator", SUPER: "SuperUser", USER: "User"}  # Microsoft app-role spelling
# Names that still count while people are moved over: old group or app-role name -> the role it gives.
LEGACY = {"coowner": ADMIN, "team": ADMIN, "client": SUPER, "adviser": USER}
LEGACY_LABEL = {"CoOwner": ADMIN, "Team": ADMIN, "Client": SUPER, "Adviser": USER}

# Screen -> the roles that may open it (administrators may open every screen). Every role sees every deal screen
# except the team's internal ones.
_ALL = frozenset(ROLES)
_INTERNAL: frozenset[str] = frozenset()  # administrators only
SCREENS: dict[str, frozenset[str]] = {
    # deal screens
    "Main": _ALL, "Scenarios": _ALL, "Dashboard": _ALL, "Reports": _ALL, "Financials": _ALL, "Model": _ALL, "Comparables": _ALL,
    "Evidence": _ALL, "Documents": _ALL, "Legal": _ALL, "Workforce": _ALL, "Leadership": _ALL,
    "Geography": _ALL, "HowItWorks": _ALL, "Sources": _ALL, "QA": _ALL,
    # the team's internal screens
    "Questions": _INTERNAL, "Requests": _INTERNAL, "Ask": _INTERNAL, "Approvals": _INTERNAL, "Templates": _INTERNAL,
    "Settings": _INTERNAL,  # administrators: read only until gate P1 closes
    # workspace screens
    "Projects": _ALL, "Repository": _ALL,
}
NO_DEAL = (None, "", "all")  # what catalog.project_of gives for client-wide files


def _settings() -> tuple[str, str]:
    return (os.environ.get("ACCESS_ROLE_GROUP", "mna-{role}@{domain}"),
            os.environ.get("ACCESS_GROUP_DOMAIN", "").strip().lower())


@dataclass(frozen=True)
class Grants:
    """What one signed-in person holds: administrator, and/or roles."""
    admin: bool = False
    roles: frozenset[str] = field(default_factory=frozenset)

    def as_list(self) -> list[str]:
        """For the session cookie and the audit line: role names only, never a token."""
        return ([ADMIN] if self.admin else []) + sorted(self.roles)

    @classmethod
    def from_list(cls, items: Iterable[str]) -> "Grants":
        items = [LEGACY.get(i, i) for i in list(items or [])]  # a cookie written before the rename
        return cls(ADMIN in items, frozenset(r for r in items if r in ROLES))

    @property
    def any(self) -> bool:
        return self.admin or bool(self.roles)

    @property
    def can_model(self) -> bool:
        """Administrators and Super users may move the inputs and download their own case; Users only view."""
        return self.admin or SUPER in self.roles

    @property
    def name(self) -> str:
        """The widest role, for /api/me: administrator, superuser, user, or "" when there is none."""
        return ADMIN if self.admin else SUPER if SUPER in self.roles else USER if USER in self.roles else ""


def role_group(role: str) -> str:
    """The Google security group for a role (administrator, superuser, user; or an old name such as coowner), or ""
    when no group domain is set."""
    pattern, domain = _settings()
    return pattern.format(role=role, domain=domain).lower() if domain else ""


def from_ms_roles(roles: Iterable[str]) -> Grants:
    """Microsoft sign-in: the app roles in the signed token. Anything else in it is ignored."""
    have = {str(r).strip().lower() for r in roles or []}
    held = {r for r in (ADMIN, *ROLES) if ROLE_LABEL[r].lower() in have}
    held |= {r for label, r in LEGACY_LABEL.items() if label.lower() in have}
    return Grants(ADMIN in held, frozenset(r for r in held if r in ROLES))


class NoRoleGroup(LookupError):
    """None of the role groups could be read. Access is refused rather than guessed."""


async def from_google(email: str, is_member: Callable[[str, str], Awaitable[bool | None]]) -> Grants:
    """Google sign-in: the role groups (new names, and the old ones until people are moved). `is_member(group, email)`
    asks Cloud Identity (main.py): True or False when the group exists, None when the group is not there (a new group not
    created yet, or an old one already retired), and it must raise when it can't tell, so an outage never quietly removes
    or adds access. A missing group counts as having no members. If no group at all can be read, `NoRoleGroup` is raised."""
    if not _settings()[1]:
        return Grants()
    held, answered = set(), False
    for name, role in [(r, r) for r in (ADMIN, *ROLES)] + list(LEGACY.items()):
        if role in held:
            continue
        got = await is_member(role_group(name), email)
        answered = answered or got is not None
        if got:
            held.add(role)
    if not answered:
        raise NoRoleGroup("no role group could be found")
    return Grants(ADMIN in held, frozenset(r for r in held if r in ROLES))


def can_view(g: Grants, screen: str, deal: str | None = "any") -> bool:
    """May this person open `screen`? Administrators: everything. Others: a role the screen allows. Content tied to
    no deal (`deal` None, "" or "all"), or a screen with no rule: administrators only."""
    if g.admin:
        return True
    if screen not in SCREENS or deal in NO_DEAL:
        return False
    return bool(g.roles & SCREENS[screen])


def can_open_file(g: Grants, deal: str | None) -> bool:
    """May this person open a file of `deal` (Documents, Evidence, downloads)? Same as the Documents screen."""
    return can_view(g, "Documents", deal)
