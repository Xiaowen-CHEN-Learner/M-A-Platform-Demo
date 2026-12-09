"""A client's price typed in the browser reaches every figure that depends on it (red-team INT-01, SPR-02, 9 Dec 2026).

Runs the built site in a real browser; skipped where Playwright or its browser is not installed. The expected figures are
worked out here from the workpaper's own numbers, not read from the page.
"""
import functools, http.server, os, pathlib, subprocess, sys, threading

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
pw = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def page():
    subprocess.run([sys.executable, str(ROOT / "tools" / "build_static.py"), "--live"], check=True, capture_output=True)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT / "site"))
    handler.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with pw.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as e:  # no browser installed here
            srv.shutdown()
            pytest.skip(f"no browser: {e}")
        pg = b.new_page()
        pg.base = f"http://127.0.0.1:{srv.server_address[1]}/"
        yield pg
        b.close()
    srv.shutdown()


def go(pg, url, price=None):
    pg.goto(pg.base + url)
    pg.evaluate("p => window.mnaCarry.set({client: p})", price)
    pg.wait_for_timeout(200)


def irr(exit_eq, equity_in, years): return (exit_eq / equity_in) ** (1 / years) - 1


def test_intermission_returns_follow_the_offer(page):
    go(page, "intermission/Model.html", 3_500_000)
    row = page.evaluate("() => [...document.querySelectorAll('section[aria-labelledby=ret-h] table')[0].querySelectorAll('tbody tr')][2].textContent.replace(/\\s+/g,' ')")
    eq_in = 3_500_000 + 1_110_000          # the price plus the projectors ($990,000) and film payables ($120,000)
    assert f"{6_917_778 / eq_in:.2f}x" in row and f"{irr(6_917_778, eq_in, 4) * 100:.1f}%" in row  # 1.50x, 10.7%
    assert "2.22x" not in row and "22.1%" not in row
    heading = page.evaluate("() => document.querySelector('section[aria-labelledby=ret-h] h3').textContent")
    assert "$3,500,000" in heading and "$4,610,000" in heading


def test_intermission_overview_return_and_range_wording_follow_the_offer(page):
    go(page, "intermission/Main.html", 3_500_000)
    assert page.evaluate("() => [...document.querySelectorAll('[data-cp=moic],[data-cp=irr]')].map(e => e.textContent)") == ["1.50x", "10.7%"]
    go(page, "intermission/QA.html", 3_500_000)
    text = page.evaluate("() => document.querySelector('[data-cp=range]').textContent")
    assert "below the indicative" not in text and "above the adviser range" in text  # $3.5M is above the adviser range, inside the others


def test_the_documented_price_label_is_replaced_when_the_reader_sets_another(page):
    go(page, "Model.html", None)
    before = page.evaluate("() => [...document.querySelectorAll('[data-cp-src]')].map(e => e.textContent)")
    assert before and all("named by the client" in t.lower() for t in before)
    go(page, "Model.html", 1_200_000)
    after = page.evaluate("() => [...document.querySelectorAll('[data-cp-src]')].map(e => e.textContent)")
    assert all(t.startswith("Set in this browser tab") and "named by the client" not in t.lower() for t in after)
    assert "ranges" in page.evaluate("() => document.getElementById('ff-summary').textContent")
