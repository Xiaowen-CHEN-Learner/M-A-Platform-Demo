"""Drive failures carry Google's reason. Run: python backend/tests/test_drive_errors.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import httpx
from app import main  # noqa: E402


def _resp(status, body):
    return httpx.Response(status, json=body, request=httpx.Request("GET", "https://www.googleapis.com/drive/v3/files"))


def test_reason_and_hint_in_detail():
    r = _resp(403, {"error": {"code": 403, "message": "Insufficient Permission",
                              "errors": [{"reason": "insufficientPermissions"}]}})
    e = main._drive_error(r, "export workbook")
    assert e.status_code == 403
    assert "export workbook" in e.detail and "insufficientPermissions" in e.detail
    assert "allow Google Drive" in e.detail and "Insufficient Permission" in e.detail


def test_reason_from_details_block():
    r = _resp(403, {"error": {"code": 403, "message": "Request had insufficient authentication scopes.",
                              "status": "PERMISSION_DENIED",
                              "details": [{"reason": "ACCESS_TOKEN_SCOPE_INSUFFICIENT"}]}})
    assert "ACCESS_TOKEN_SCOPE_INSUFFICIENT" in main._drive_error(r, "find workbook").detail


def test_non_json_error_still_readable():
    r = httpx.Response(500, text="oops", request=httpx.Request("GET", "https://x"))
    e = main._drive_error(r, "download")
    assert e.status_code == 500 and "unknown reason" in e.detail


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v(); print("ok", k)
