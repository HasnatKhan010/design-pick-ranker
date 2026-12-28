"""Exercise the Proofs workflow against a disposable static demo."""
import json
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import expect, sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory="_site")) as server, sync_playwright() as p:
    Thread(target=server.serve_forever, daemon=True).start()
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_default_timeout(9000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    url = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].startswith("http") else f"http://127.0.0.1:{server.server_port}/"
    page.goto(url)
    page.get_by_role("button", name="Proofs", exact=True).click()
    page.wait_for_selector(".work")
    page.evaluate("document.fonts.ready")
    for width in (320, 390, 768, 1024, 1366):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        if "--capture" in sys.argv and width in (390, 1366):
            page.screenshot(path=f"_site/check{width}.png")
    page.locator(".upload input").set_input_files(["samples/00-Forma.png", "samples/01-Pulse.png"])
    expect(page.locator(".proofgrid .sheet")).to_have_count(10)
    card = page.locator(".proofgrid .sheet").filter(has_text="00-Forma")
    card.locator("input").check()
    card.locator("textarea").fill("Check contrast <script>bad()</script>")
    with page.expect_download() as proof:
        page.locator("#makeProof").click()
    reviewer = browser.new_page()
    reviewer.on("pageerror", lambda e: errors.append(str(e)))
    reviewer.set_content(proof.value.path().read_text(encoding="utf-8"))
    expect(reviewer.locator("article")).to_have_count(1)
    reviewer.locator("select").select_option(label="Revise")
    reviewer.locator("textarea").fill("Adjust spacing")
    with reviewer.expect_download() as feedback:
        reviewer.locator("button").click()
    text = feedback.value.path().read_text(encoding="utf-8")
    assert "Revise" in text and "Adjust spacing" in text and "00-Forma" in text
    assert not errors, errors
    print("Proofs passed", url)
    browser.close()
    server.shutdown()
