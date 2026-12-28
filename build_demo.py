"""Allowlisted Pages build. Never opens a journal or user asset directory."""
import json
from pathlib import Path
import shutil

import layout
import vision

out = Path("_site")
out.mkdir(exist_ok=True)
for name in ("index.html","work.js","work.css","app.js","common.js","blind.js","base.css","style.css","logo.svg","font.css","OFL.txt"):
    shutil.copy(Path("web") / name, out)
shutil.copy("demo.js", out)
items = []
for i, name in enumerate(("Forma","Pulse","Orbit","Field","Shift","Index","Frame","Loop")):
    filename = f"{i:02}-{name}.png"
    raw = (Path("samples") / filename).read_bytes()
    image = vision.decode(raw)
    (out / filename).write_bytes(raw)
    items.append(dict(name=name, family=f"{i:02}", src="./"+filename,
                      grid=vision.encode(image).tolist(), pca=layout.encode(image).tolist()))
seed = {"items":items,"basis":layout.weights().tolist(),"grid":vision.VERSION,"pca":layout.VERSION,
        "minimum":vision.MIN_LESSONS,"margins":{vision.VERSION:vision.MARGIN,layout.VERSION:layout.MARGIN}}
(out/"fixtures.js").write_text("const fixtures="+json.dumps(seed)+";\n",encoding="utf8")
html = (out/"index.html").read_text(encoding="utf8").replace("/web/","./")
html = html.replace('<script defer src="./app.js">','<script defer src="./fixtures.js"></script>\n'
                    '  <script defer src="./demo.js"></script>\n  <script defer src="./app.js">')
html = html.replace("Local only","Demo · Resets on reload")
html = html.replace('<body>', '<body><a class="cloud-entry" href="https://fieldwork-studio-hk.vercel.app/" '
                    'style="display:block;padding:7px 12px;background:#193a33;color:white;text-align:center;font:14px system-ui">'
                    'Sign in to save and share work in Fieldwork Studio ↗</a>')
(out/"index.html").write_text(html,encoding="utf8")
