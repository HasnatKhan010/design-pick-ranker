"""Local brief, image cache, display log and reversible lessons."""
import itertools
import random
import sqlite3
from datetime import datetime, timezone

import numpy as np
import blind
import layout
from local import BASE, require
from vision import decode, encode, direction, MARGIN, MIN_LESSONS, VERSION


def migrate(db):
    if "encoder" not in {r["name"] for r in db.execute("PRAGMA table_info(brief)")}:
        db.execute("ALTER TABLE brief ADD COLUMN encoder TEXT NOT NULL DEFAULT 'grid-edges-v1'")
    if "encoder" not in {r["name"] for r in db.execute("PRAGMA table_info(review)")}:
        db.execute("ALTER TABLE review ADD COLUMN encoder TEXT NOT NULL DEFAULT 'grid-edges-v1'")


def switch(db, key, version):
    require(version in (VERSION, layout.VERSION), "Unknown encoder.", 422)
    brief(db, key)
    db.execute("UPDATE brief SET encoder=? WHERE id=?", (version, key))
    return gallery(db, key)


def initialize(db):
    db.executescript("""
    CREATE TABLE brief(id INTEGER PRIMARY KEY, name TEXT UNIQUE COLLATE NOCASE, note TEXT DEFAULT '');
    CREATE TABLE asset(id INTEGER PRIMARY KEY AUTOINCREMENT, brief INTEGER REFERENCES brief,
        name TEXT, family TEXT, raw BLOB, mime TEXT);
    CREATE TABLE feature(asset INTEGER REFERENCES asset ON DELETE CASCADE, version TEXT,
        embedding BLOB, PRIMARY KEY(asset,version));
    CREATE TABLE review(id INTEGER PRIMARY KEY AUTOINCREMENT, brief INTEGER REFERENCES brief,
        a INTEGER REFERENCES asset ON DELETE CASCADE, b INTEGER REFERENCES asset ON DELETE CASCADE,
        shown TEXT, forecast TEXT, choice TEXT CHECK(choice IN ('A','B','tie','skip')),
        taught INTEGER DEFAULT 0 CHECK(taught IN (0,1)), CHECK(a<>b));
    """)
    blind.migrate(db)
    migrate(db)
    for key, label in enumerate(("Client decks", "Event posters"), 1):
        db.execute("INSERT INTO brief(id,name) VALUES(?,?)", (key, label))
        for path in sorted((BASE/"samples").glob("*.png")):
            family, name = path.stem.split("-", 1)
            add(db, key, name, family, path.read_bytes())


def brief(db, key):
    row = db.execute("SELECT * FROM brief WHERE id=?", (key,)).fetchone()
    require(row)
    return dict(row)


def add(db, key, name, family, raw):
    version = brief(db, key)["encoder"]
    require(name.strip() and family.strip(), "Name the image and its family.", 422)
    require(len(raw) <= 8_000_000, "Maximum file size is 8 MB.", 422)
    try:
        image = decode(raw)
    except ValueError as exc:
        require(False, str(exc), 422)
    mime = "image/png" if raw.startswith(b"\x89PNG") else "image/jpeg"
    asset = db.execute("INSERT INTO asset(brief,name,family,raw,mime) VALUES(?,?,?,?,?)",
                       (key, name.strip(), family.strip(), sqlite3.Binary(raw), mime)).lastrowid
    db.execute("INSERT INTO feature VALUES(?,?,?)", (asset, version, (layout.encode if version == layout.VERSION else encode)(image).tobytes()))
    return asset


def vectors(db, key):
    version = brief(db, key)["encoder"]
    project = layout.encode if version == layout.VERSION else encode
    rows = db.execute("""SELECT a.id, f.embedding FROM asset a LEFT JOIN feature f
        ON a.id=f.asset AND f.version=? WHERE a.brief=?""", (version, key)).fetchall()
    result = {}
    for r in rows:
        if r["embedding"] is None:
            raw = db.execute("SELECT raw FROM asset WHERE id=?", (r["id"],)).fetchone()[0]
            vec = project(decode(raw))
            db.execute("INSERT INTO feature VALUES(?,?,?)", (r["id"], version, vec.tobytes()))
        else:
            vec = np.frombuffer(r["embedding"], dtype="<f4")
        result[r["id"]] = vec
    return result


def gallery(db, key):
    info = brief(db, key)
    margin = layout.MARGIN if info["encoder"] == layout.VERSION else MARGIN
    v = vectors(db, key)
    reviews = [dict(x) for x in db.execute("""SELECT * FROM review WHERE brief=? AND choice IS NOT NULL
        ORDER BY id DESC""", (key,))]
    differences = [(v[r["a"]]-v[r["b"]]) * (1 if r["choice"] == "A" else -1)
                   for r in reviews if r["taught"] and r["choice"] in ("A", "B")]
    vector = direction(differences)
    learned = {r[k] for r in reviews if r["taught"] for k in ("a", "b")}
    rows = [dict(x) for x in db.execute("SELECT id,name,family FROM asset WHERE brief=? ORDER BY id", (key,))]
    for row in rows:
        row["score"] = float(v[row["id"]] @ vector) if vector is not None else None
        row["seen"] = row["id"] in learned
    rows.sort(key=lambda x: -(x["score"] or 0))
    for i, row in enumerate(rows):
        row["close"] = vector is not None and any(
            abs(rows[j]["score"]-row["score"]) < margin for j in (i-1, i+1) if 0 <= j < len(rows))
    decided = {frozenset([r["a"], r["b"]]) for r in reviews if r["taught"] or r["choice"] == "tie"}
    pending_pairs = []
    if vector is not None and len(differences) >= MIN_LESSONS:
        for left, right in zip(rows, rows[1:]):
            gap = abs(left["score"] - right["score"])
            if gap < margin and frozenset([left["id"], right["id"]]) not in decided:
                pending_pairs.append({
                    "a": left["id"], "b": right["id"],
                    "a_name": left["name"], "b_name": right["name"],
                    "a_score": round(left["score"], 4), "b_score": round(right["score"], 4),
                    "gap": round(gap, 4),
                })
    return dict(brief=info, images=rows, reviews=reviews, lessons=len(differences),
                minimum=MIN_LESSONS, margin=margin, encoder=info["encoder"], pending_pairs=pending_pairs)


def present(db, key, ids=None, rng=None):
    rng = rng or random.SystemRandom()
    state = gallery(db, key)
    images = {r["id"]: r for r in state["images"]}
    require(len(images) >= 2, "Add at least two images to compare.", 422)
    if ids is None:
        done = {frozenset([r["a"], r["b"]]) for r in state["reviews"]}
        pairs = list(itertools.combinations(images, 2))
        unseen = [pair for pair in pairs if frozenset(pair) not in done]
        pool = unseen or pairs
        if not state["reviews"]:
            pair = pool[0]
        elif state["lessons"] == 0:
            pair = rng.choice(pool)
        else:
            pair = min(pool, key=lambda p: abs(images[p[0]]["score"] - images[p[1]]["score"]))
    else:
        require(len(set(ids)) == 2 and all(i in images for i in ids), "Use two images from this brief.", 422)
        pair = ids
    a, b = rng.sample(list(pair), 2)
    forecast = "warming up"
    if state["lessons"] >= MIN_LESSONS:
        gap = images[a]["score"] - images[b]["score"]
        forecast = "too close" if abs(gap) < state["margin"] else ("A" if gap > 0 else "B")
    review = db.execute("INSERT INTO review(brief,a,b,shown,forecast,encoder) VALUES(?,?,?,?,?,?)",
                        (key, a, b, datetime.now(timezone.utc).isoformat(), forecast, state["encoder"])).lastrowid
    return {"id": review, "a": a, "b": b}


def choose(db, key, review, choice, teach):
    require(choice in ("A", "B", "tie", "skip"), "Invalid response.", 422)
    require(not teach or choice in ("A", "B"), "Ties and skips cannot be taught.", 422)
    updated = db.execute("""UPDATE review SET choice=?,taught=? WHERE id=? AND brief=? AND choice IS NULL""",
                         (choice, teach, review, key))
    require(updated.rowcount, "That pair has expired or was already answered.", 409)
    if teach:
        blind.expose(db, key, review)


def withdraw(db, key, review):
    row = db.execute("UPDATE review SET taught=0 WHERE id=? AND brief=? AND taught=1", (review, key))
    require(row.rowcount, "No active lesson.")


def remove(db, key, asset):
    require(db.execute("DELETE FROM asset WHERE id=? AND brief=?", (asset, key)).rowcount)
