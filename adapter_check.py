"""Check two Design Pick clients using a local stand-in for the cloud transport."""
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


MOCK = """
window.changes = 0
window.cloud = {
    register: async adapter => {
        window.adapter = adapter
        await adapter.refresh()
    },
    changed: () => window.changes++,
    upload: async file => {
        const id = crypto.randomUUID()
        const cache = await caches.open("test-assets")
        await cache.put('/'+id,new Response(file))
        return id
    },
    download: async id => {
        const response = await caches.match('/'+id)
        if(!response)throw Error('Missing asset')
        return new Blob([await response.arrayBuffer()],{type:'application/octet-stream'})
    }
}
"""


def exercise(browser, url):
    context = browser.new_context()
    context.add_init_script(MOCK)
    context.route("**/cloud.js*", lambda route: route.fulfill(body="", content_type="text/javascript"))
    errors = []

    def client():
        page = context.new_page()
        page.set_default_timeout(10000)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url)
        expect(page.locator("#makeProof")).to_be_visible()
        expect(page.locator(".proofzoom")).to_have_count(0)
        assert page.evaluate("window.changes") == 0
        return page

    first = client()
    files = [str(f) for f in sorted(Path("samples").glob("0?-*.png"))]
    first.locator(".upload input").set_input_files(files)
    expect(first.locator(".proofzoom")).to_have_count(len(files))
    first.locator(".pick input").first.check()
    first.locator(".proofgrid textarea").first.fill("Logo <b>placement</b>")
    assert first.evaluate("window.changes") >= len(files) + 2

    first.evaluate("""async () => {
        for(const ids of [[1,2],[1,3],[2,3]]){
            const pair = await demo.api('1/pairs',ids)
            await demo.api('1/pairs/'+pair.id,{choice:'A', teach:true})
        }
        await demo.api('1/assessments',{})
        await demo.api('1/pairs')
    }""")
    saved = first.evaluate("adapter.read()")
    assert "blob:" not in json.dumps(saved)
    assert "src" not in saved["briefs"][0]["items"][0]
    assert len(saved["briefs"][0]["reviews"]) == 3
    second = client()
    second.evaluate("async s=>{await adapter.write(s);await adapter.refresh()}", saved)
    assert second.evaluate("window.changes") == 0
    assert second.evaluate("adapter.read()") == saved
    # Randomized comparison order can change rankings. Check the marked design by name.
    card = second.locator(".proofgrid .sheet").filter(has_text="00-Forma")
    expect(card.locator(".pick input")).to_be_checked()
    expect(card.locator("textarea")).to_have_value("Logo <b>placement</b>")
    second.evaluate("Promise.all([...document.images].map(i=>i.decode()))")
    # Team controls precede the app picker in production.
    first.evaluate("""() => document.body.insertAdjacentHTML('afterbegin',
        '<select id="spaces"><option value="team">Team</option></select>')""")
    first.get_by_label("Design brief").select_option("new")
    expect(first.locator("#spaces")).to_have_value("team")
    first.keyboard.press("Escape")
    first.evaluate("navigate('compare',[1,2])")
    first.locator("#teach").check()
    original = first.evaluate("[pair.a,pair.b]")
    second.locator(".proofgrid textarea").first.fill("Remote edit")
    remote = second.evaluate("adapter.read()")
    first.evaluate("async s=>{await adapter.write(s);await adapter.refresh()}", remote)
    assert first.evaluate("[pair.a,pair.b]") == original
    expect(first.locator("#teach")).to_be_checked()
    assert first.evaluate("adapter.read()") == remote
    second.evaluate("""async () => {
        const sheet=(await adapter.read()).briefs[0].sheets[0]
        await demo.api('1/assessments/return',sheet.codes)
        await demo.api('1/images/1',undefined,'DELETE')
    }""")
    updated = second.evaluate("adapter.read()")
    assert len(updated["briefs"][0]["items"]) == len(files) - 1
    assert updated["briefs"][0]["sheets"][0]["hit"]
    first.evaluate("async s=>{await adapter.write(s);await adapter.refresh()}", updated)
    assert 1 not in first.evaluate("[pair.a,pair.b]")
    expect(first.locator("#teach")).not_to_be_checked()
    first.evaluate("navigate('proofs')")
    expect(first.locator(".proofzoom")).to_have_count(len(files) - 1)
    assert first.evaluate("""async () => {
        for(const bad of [{id:'1" onclick="bad()'}, {asset:'https://example.invalid/'},
            {asset:crypto.randomUUID()}]){
            const snapshot=await adapter.read()
            Object.assign(snapshot.briefs[0].items[0],bad)
            try {await adapter.write(snapshot);return false} catch {}
        }
        return true
    }""")
    assert first.evaluate("adapter.read()") == updated
    assert not errors, errors
    context.close()


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory="_site")) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                exercise(browser, f"http://127.0.0.1:{server.server_port}/#proofs")
                browser.close()
            print("Design Pick cloud adapter passed")
        finally:
            server.shutdown()
