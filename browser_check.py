"""Exercise a fresh in-memory demo tab. Never run against a personal library."""
import json
import re
import sys
import os
import tempfile
import subprocess
import socket
import time
import urllib.request
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import expect, sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def scratch_server():
    with tempfile.TemporaryDirectory() as root, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()
        url = f"http://127.0.0.1:{port}/"
        process = subprocess.Popen([os.environ.get("DESIGN_PYTHON",sys.executable), "-m", "uvicorn",
                                    "app:app", "--port", str(port), "--log-level", "warning"],
                                   env=dict(os.environ, STUDIO_DB=root+"/test.sqlite3"))
        try:
            for _ in range(100):
                if process.poll() is not None:
                    raise RuntimeError("Scratch server stopped")
                try:
                    with urllib.request.urlopen(url, timeout=1):
                        break
                except OSError:
                    time.sleep(.2)
            else:
                raise RuntimeError("Scratch server failed to start")
            yield url
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait()


def check(browser, url, width, local=False):
    page = browser.new_page(viewport={"width":width, "height":920})
    page.set_default_timeout(10000)
    errors=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.goto(url)
    assert page.evaluate("typeof window.demo === 'object'") != local
    button=lambda name:page.get_by_role("button", name=name, exact=True)
    brief=page.get_by_label("Design brief")
    shots="--capture" in sys.argv and not local

    def ready():
        page.wait_for_selector("main:not([inert]) .intro")
        page.evaluate("Promise.all([...document.images].map(i=>i.decode()))")
        page.evaluate("document.fonts.ready")

    ready()
    for size in (320,375,690,700,820,1050,width):
        page.set_viewport_size({"width":size,"height":920})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),size
    if shots:
        page.screenshot(path=f"_site/home-{width}.png",full_page=True)
    button("Enlarge A").click()
    expect(page.locator("dialog img")).to_be_visible()
    page.keyboard.press("Escape")
    button("Brief notes").click()
    page.locator("dialog input[type=file]").set_input_files("samples/choice.json")
    expect(page.locator("textarea")).to_have_value(re.compile("Editorial toolkit.*"))
    button("Save notes").click()
    expect(page.locator("dialog")).not_to_be_visible()
    expect(page.get_by_text("Client decks · Decision attached")).to_be_visible()
    for i,(left,right) in enumerate([("Forma","Pulse"),("Forma","Orbit"),("Orbit","Pulse")]):
        button("Shortlist").click()
        ready()
        for name in (left,right):
            page.get_by_label("Select "+name,exact=True).check()
        button("Compare selected").click()
        ready()
        page.get_by_label("Teach this choice").check()
        page.locator(".art").filter(has_text=left).click()
        expect(page.locator(".guidance b")).to_contain_text(str(i+1))
    button("Shortlist").click()
    ready()
    expect(page.locator(".tile")).to_have_count(8)
    if shots:
        page.locator("#toast").wait_for(state="hidden")
        page.screenshot(path=f"_site/gallery-{width}.png",full_page=True)
    with page.expect_download() as download:
        button("Export top three").click()
    assert download.value.path().read_text(encoding="utf8").count("<figure>")==3
    page.get_by_label("Image encoder").select_option("layout-pca-v1")
    expect(page.get_by_text("A gap under 0.16",exact=False)).to_be_visible()
    button("Blind review").click()
    ready()
    with page.expect_download() as sheet:
        button("Export blind sheet").click()
    html=sheet.value.path().read_text(encoding="utf8")
    assert all(x not in html for x in ("Forma","Pulse","Client decks","score","layout-pca-v1","/api/"))
    reviewer=browser.new_page()
    reviewer.set_content(html)
    cards=reviewer.locator("main button")
    expect(cards).to_have_count(5)
    for i in range(5):
        cards.nth(i).click()
    reviewer.locator("#undo").click()
    cards.last.click()
    with reviewer.expect_download() as ranking:
        reviewer.locator("#send").click()
    raw=ranking.value.path().read_bytes()
    assert len(set(json.loads(raw)))==5
    reviewer.close()
    page.locator("main input[type=file]").set_input_files(
        {"name":"ranking.json","mimeType":"application/json","buffer":raw})
    expect(page.get_by_text("1 in the top three",exact=False)).to_be_visible()
    button("History").click()
    ready()
    expect(page.locator(".entry")).to_have_count(3)
    page.get_by_text("Withdraw lesson").first.click()
    expect(page.locator(".entry .gray")).to_have_count(1)
    brief.select_option("2")
    expect(page.locator(".empty")).to_be_visible()
    button("Add image").click()
    page.locator("[name=name]").fill("Test upload")
    page.locator("[name=family]").fill("00")
    page.locator("dialog input[type=file]").set_input_files("samples/00-Forma.png")
    button("Add to brief").click()
    expect(page.locator(".tile")).to_have_count(9)
    page.once("dialog",lambda dialog:dialog.accept())
    page.locator(".tile").filter(has_text="Test upload").get_by_label("Remove image").click()
    expect(page.locator(".tile")).to_have_count(8)
    page.reload()
    ready()
    expect(page.locator(".guidance b")).to_contain_text("2 lessons" if local else "0 lessons")
    assert not errors,errors
    print(width,"SQLite" if local else "Pages","passed",flush=True)
    page.close()


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory="_site")) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        url = next((s for s in sys.argv if s.startswith("http")), f"http://127.0.0.1:{server.server_port}/")
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for width in (1366,390):
                check(browser,url,width)
            if "--local" in sys.argv:
                with scratch_server() as local_url:
                    check(browser,local_url,1280,local=True)
            browser.close()
        server.shutdown()
