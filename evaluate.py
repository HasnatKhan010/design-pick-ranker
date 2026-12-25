"""Scripted personas on generated art. No application data or external weights."""
import itertools
import json
import random

import numpy as np
from artwork import render
from local import connect
import studio
from vision import encode, direction, compare, MARGIN

SEED = 204
MILESTONES = (1, 3, 8, 16, 32)


def run(balanced=True):
    rng = random.Random(SEED)
    data = {}
    for family in range(18):
        for variant in range(4 if balanced else 3):
            im = render(family, variant, balanced=balanced)
            image_id = (family, variant)
            # Independent script favours bright, compact layouts for decks and
            # warm, oversized designs for events. It reads the layout specification.
            rgb = np.asarray(im, dtype=np.float32).mean(axis=(0, 1)) / 255
            compact = float((family+variant) % 2 == 0)
            data[image_id] = (encode(im), {
                "decks": float(0.55*compact + 0.45*rgb.mean()),
                "events": float(0.58*(1-compact) + 0.42*(rgb[0]-rgb[2])),
            })
    train = [key for key in data if key[0] < 12]
    test = [key for key in data if key[0] >= 12]
    def pairs(items, n):
        pool = [(a,b) for a,b in itertools.combinations(items, 2) if a[0] != b[0]]
        return [rng.sample([a,b], 2) for a,b in rng.sample(pool, n)]
    training, final = pairs(train, 80), pairs(test, 96)
    galleries = [rng.sample(test, 8) for _ in range(32)]
    report = {"balanced": balanced, "seed": SEED, "margin": MARGIN, "training_families": list(range(12)),
              "held_out_families": list(range(12,18)), "synthetic": {}}
    for brief in ("decks", "events"):
        def value(k):
            return data[k][1][brief]
        lessons = []
        for idx, (a,b) in enumerate(training):
            if idx % 17 and abs(value(a)-value(b)) >= 0.045:
                lessons.append((a,b) if value(a) > value(b) else (b,a))
        valid = [(a,b) for i,(a,b) in enumerate(final) if i % 17 and abs(value(a)-value(b)) >= 0.045]
        skips = sum(i % 17 == 0 for i in range(len(final)))
        results = {"skips": skips, "ties": len(final)-len(valid)-skips, "eligible": len(valid)}
        for count in MILESTONES:
            results[count] = {}
            for method in ("left", "colour", "spatial"):
                def vector(k):
                    return data[k][0][:3] if method == "colour" else data[k][0]
                d = direction([vector(a)-vector(b) for a,b in lessons[:count]])
                def pick(a,b):
                    return "A" if method == "left" else compare(vector(a), vector(b), d)
                issued = correct = inconsistent = 0
                for a,b in valid:
                    choice = pick(a,b)
                    if choice == "defer":
                        continue
                    issued += 1
                    correct += choice == ("A" if value(a)>value(b) else "B")
                    inconsistent += choice == pick(b,a)
                hits = 0
                for gallery in galleries:
                    ranked = gallery if method == "left" else sorted(gallery, key=lambda k: -float(vector(k) @ d))
                    hits += max(gallery, key=value) in ranked[:3]
                results[count][method] = {
                    "agreement": round(correct / issued, 3) if issued else None,
                    "coverage": round(issued/len(valid), 3), "defer": len(valid)-issued,
                    "reversal_error": round(inconsistent/issued, 3) if issued else None,
                    "top3_hit": hits/len(galleries)}
                if method != "left":
                    assert inconsistent == 0
        report["synthetic"][brief] = results
    # The same gallery exists independently under both brief IDs.
    db = connect()
    studio.initialize(db)
    def scores(key):
        return {r["name"]: r["score"] for r in studio.gallery(db, key)["images"]}
    for key in (1, 2):
        ids = [r["id"] for r in studio.gallery(db, key)["images"]]
        for i in range(4):
            pair = studio.present(db, key, ids[2*i:2*i+2], rng)
            winner = ids[2*i + key - 1]
            studio.choose(db, key, pair["id"], "A" if pair["a"] == winner else "B", True)
            if key == 1:
                last = pair["id"]
    before, control = scores(1), scores(2)
    studio.withdraw(db, 1, last)
    after = scores(1)
    report["withdrawal"] = {"decks_max_shift": max(abs(before[k]-after[k]) for k in before),
                            "events_unchanged": control == scores(2),
                            "same_image": {"name": "Forma", "deck_score_before": before["Forma"],
                                           "event_score": control["Forma"], "deck_score_after": after["Forma"]}}
    assert report["withdrawal"]["events_unchanged"] and report["withdrawal"]["decks_max_shift"] > 0
    db.close()
    return report


if __name__ == "__main__":
    import sys
    print(json.dumps(run("--confounded" not in sys.argv), indent=2))
