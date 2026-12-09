"""Sign-in with Microsoft Entra ID (work or school accounts).

Off unless every setting below is present, so a missing value fails closed.

  MS_CLIENT_ID             Application (client) ID of the Entra app registration  (plain env)
  MICROSOFT_CLIENT_SECRET  its client secret                                        (Secret Manager)
  MS_ALLOWED_TENANTS       comma-separated Entra tenant IDs we trust                (plain env)
  MS_ALLOWED_EMAILS        comma-separated emails allowed to sign in this way       (plain env)
  MS_HOME_TENANT           optional: the tenant every Microsoft sign-in goes through (plain env). People from
                           other companies are invited to it as guests, so its admin assigns their app roles.
                           Unset: each person signs in at their own company, whose admin assigns the roles.

Why tenants as well as emails: the app is registered as multi-tenant, and the email
claim in a Microsoft token is set by whoever administers that person's tenant. An
admin of some other company could create a user with an allowed address. The tenant ID
(`tid`) is covered by Microsoft's signature, so access needs a trusted tenant AND an
allowed address.
"""
from __future__ import annotations

import base64
import hashlib
import os
import secrets
import time
import urllib.parse

import httpx
import jwt

CLIENT_ID = os.environ.get("MS_CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("MICROSOFT_CLIENT_SECRET", "")
TENANTS = {t.strip().lower() for t in os.environ.get("MS_ALLOWED_TENANTS", "").split(",") if t.strip()}
EMAILS = {e.strip().lower() for e in os.environ.get("MS_ALLOWED_EMAILS", "").split(",") if e.strip()}

HOME_TENANT = os.environ.get("MS_HOME_TENANT", "").strip().lower()
AUTHORITY = f"https://login.microsoftonline.com/{HOME_TENANT or 'organizations'}"
KEYS_URL = "https://login.microsoftonline.com/common/discovery/v2.0/keys"
SCOPE = "openid profile email"
KEYS_TTL = 3600

_keys: dict = {"at": 0.0, "jwks": None}


class MsAuthError(Exception):
    """A sign-in check failed. `code` is safe to log; `str(e)` is safe to show the person."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def enabled() -> bool:
    return bool(CLIENT_ID and CLIENT_SECRET and TENANTS and EMAILS)


def challenge(verifier: str) -> str:
    """PKCE S256 challenge for a code verifier."""
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()


def authorize_url(redirect_uri: str, state: str, nonce: str, code_challenge: str) -> str:
    q = urllib.parse.urlencode({
        "client_id": CLIENT_ID, "response_type": "code", "redirect_uri": redirect_uri, "response_mode": "query",
        "scope": SCOPE, "state": state, "nonce": nonce, "code_challenge": code_challenge,
        "code_challenge_method": "S256", "prompt": "select_account"})
    return f"{AUTHORITY}/oauth2/v2.0/authorize?{q}"


async def exchange_code(code: str, redirect_uri: str, verifier: str) -> httpx.Response:
    async with httpx.AsyncClient(timeout=20) as c:
        return await c.post(f"{AUTHORITY}/oauth2/v2.0/token", data={
            "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET, "code": code, "redirect_uri": redirect_uri,
            "grant_type": "authorization_code", "code_verifier": verifier, "scope": SCOPE})


async def signing_keys(force: bool = False) -> dict:
    """Microsoft's public signing keys, cached for an hour."""
    if force or not _keys["jwks"] or time.time() - _keys["at"] > KEYS_TTL:
        async with httpx.AsyncClient(timeout=20) as c:
            r = await c.get(KEYS_URL)
        r.raise_for_status()
        _keys.update(at=time.time(), jwks=r.json())
    return _keys["jwks"]


def allowed(email: str, tid: str) -> bool:
    return bool(email) and email.lower() in EMAILS and tid.lower() in TENANTS


def validate_id_token(raw: str, jwks: dict, *, client_id: str, nonce: str,
                      tenants: set[str], emails: set[str]) -> dict:
    """Check a Microsoft ID token and return {email, tid, oid, roles}. Raises MsAuthError on any failure.
    Checks: RS256 signature from Microsoft's published keys, audience, expiry, nonce, an issuer that matches the
    token's own tenant, a trusted tenant, and an allowed address."""
    try:
        header = jwt.get_unverified_header(raw)
    except jwt.PyJWTError:
        raise MsAuthError("malformed", "The Microsoft sign-in response was not valid.")
    if header.get("alg") != "RS256":
        raise MsAuthError("bad_alg", "The Microsoft sign-in response was not valid.")
    jwk = next((k for k in jwks.get("keys", []) if k.get("kid") == header.get("kid")), None)
    if not jwk:
        raise MsAuthError("unknown_key", "The Microsoft sign-in response was not valid.")
    try:
        claims = jwt.decode(raw, jwt.PyJWK(jwk).key, algorithms=["RS256"], audience=client_id, leeway=60,
                            options={"require": ["exp", "iat", "aud", "iss"], "verify_iss": False})
    except jwt.PyJWTError as e:
        raise MsAuthError("bad_token", "The Microsoft sign-in response was not valid.") from e
    tid = str(claims.get("tid", "")).lower()
    if not tid or claims.get("iss") != f"https://login.microsoftonline.com/{tid}/v2.0":
        raise MsAuthError("bad_issuer", "The Microsoft sign-in response was not valid.")
    if not secrets.compare_digest(str(claims.get("nonce", "")), nonce):
        raise MsAuthError("bad_nonce", "The sign-in did not match this browser. Try again.")
    if tid not in tenants or (HOME_TENANT and tid != HOME_TENANT):
        raise MsAuthError("tenant_not_allowed", "Your organization is not set up for this app yet.")
    candidates = {str(claims.get(k, "")).lower() for k in ("email", "preferred_username", "upn")} - {""}
    match = candidates & emails
    if not match:
        who = next(iter(sorted(candidates)), "This account")
        raise MsAuthError("email_not_allowed", f"{who} is not on the project team list.")
    roles = claims.get("roles")  # app roles assigned in the signing tenant (the home tenant, if set) (e.g. Auditor); signed like the rest
    roles = sorted({r for r in roles if isinstance(r, str)}) if isinstance(roles, list) else []
    return {"email": sorted(match)[0], "tid": tid, "oid": str(claims.get("oid", "")), "roles": roles}
