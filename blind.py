"""Review snapshots are evaluation records. No score or library identifier leaves the sheet."""
import json
import random
import secrets
from datetime import datetime, timezone

from local import require


def migrate(db):
    db.execute("""CREATE TABLE IF NOT EXISTS exposure(
        brief INTEGER REFERENCES brief, family TEXT, PRIMARY KEY(brief,family))""")
    db.execute("""CREATE TABLE IF NOT EXISTS assessment(
        id INTEGER PRIMARY KEY, brief INTEGER REFERENCES brief, created TEXT,
        snapshot TEXT, encoder TEXT, ordering TEXT, hit INTEGER)""")
    # Older databases cannot distinguish withdrawals from untrained answers.
    db.execute("""INSERT OR IGNORE INTO exposure SELECT DISTINCT a.brief, lower(a.family)
        FROM review r JOIN asset a ON a.id IN (r.a,r.b) WHERE r.choice IN ('A','B')""")


def expose(db, key, review):
    db.execute("""INSERT OR IGNORE INTO exposure SELECT a.brief, lower(a.family)
        FROM review r JOIN asset a ON a.id IN (r.a,r.b) WHERE r.brief=? AND r.id=?""",
               (key, review))


def candidates(db, key, state):
    seen = {r[0].casefold() for r in db.execute("SELECT family FROM exposure WHERE brief=?", (key,))}
    return [r for r in state["images"] if r["family"].casefold() not in seen]


def create(db, key, state):
    rows = candidates(db, key, state)
    require(state["lessons"] >= state["minimum"], "Teach three comparisons first.", 422)
    require(4 <= len(rows) <= 64, "Use 4 to 64 designs from untouched families.", 422)
    snapshot = {secrets.token_hex(6): r["id"] for r in rows}
    db.execute("INSERT INTO assessment(brief,created,snapshot,encoder) VALUES(?,?,?,?)",
               (key, datetime.now(timezone.utc).isoformat(), json.dumps(snapshot), state["encoder"]))
    items = list(snapshot.items())
    random.SystemRandom().shuffle(items)
    return [{"code": k, "image": v} for k, v in items]


def submit(db, key, state, order):
    require(len(order) == len(set(order)), "Each ID must appear once.", 422)
    for row in db.execute("SELECT * FROM assessment WHERE brief=? AND ordering IS NULL", (key,)):
        snapshot = json.loads(row["snapshot"])
        if set(order) != set(snapshot):
            continue
        require(set(snapshot.values()) == {r["id"] for r in candidates(db, key, state)},
                "The candidate set changed. Export a new sheet.", 409)
        hit = order[0] in list(snapshot)[:3]
        db.execute("UPDATE assessment SET ordering=?,hit=? WHERE id=?", (json.dumps(order), hit, row["id"]))
        return {"hit": hit}
    require(False, "No matching open sheet in this brief. Check all IDs and previous imports.", 422)


def summary(db, key, state):
    rows = db.execute("SELECT created,encoder,hit FROM assessment WHERE brief=? AND ordering IS NOT NULL "
                      "ORDER BY id DESC", (key,)).fetchall()
    return {"available": len(candidates(db, key, state)), "results": [dict(r) for r in rows]}
