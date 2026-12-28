"""Development-only threshold selection and separate final family evaluation."""
import argparse
import itertools
import json
import platform
import random
from time import perf_counter_ns

import numpy as np
import PIL
import layout
import vision
from artwork import render

METHODS = {"grid":vision.encode, "pca":layout.encode}
SEED = 204
TRIALS = (.04,.08,.12,.16,.20,.24)


def run(final=False):
    rng = random.Random(SEED)
    labels = {}
    features = {name:{} for name in METHODS}
    timings = {name:[] for name in METHODS}
    layout.weights()
    for f in list(range(8))+list(range(12,18) if final else range(8,12)):
        for variant in range(4):
            key = f,variant
            image = render(f,variant)
            rgb = np.asarray(image,dtype=np.float32).mean(axis=(0,1))/255
            compact = float((f+variant)%2==0)
            labels[key] = {"decks":.55*compact+.45*rgb.mean(),
                           "events":.58*(1-compact)+.42*(rgb[0]-rgb[2])}
            for name,encode in METHODS.items():
                start = perf_counter_ns()
                features[name][key] = encode(image)
                timings[name].append((perf_counter_ns()-start)/1e6)
    train = [k for k in labels if k[0]<8]
    held = [k for k in labels if k[0]>=8]

    def pairs(items,n):
        pool = [(a,b) for a,b in itertools.combinations(items,2) if a[0]!=b[0]]
        return [rng.sample(pair,2) for pair in rng.sample(pool,n)]

    teaching = pairs(train,80)
    test = pairs(held,96)
    galleries = [rng.sample(held,8) for _ in range(32)]
    report = {"seed":SEED,"training":list(range(8)),"evaluation":sorted({k[0] for k in held}),
              "system":[platform.processor(),platform.python_version(),PIL.__version__],"models":{}}
    for name,vec in features.items():
        results = {}
        for target in ("decks","events"):
            def value(k):
                return labels[k][target]

            lessons = [(a,b) if value(a)>value(b) else (b,a) for i,(a,b) in enumerate(teaching)
                       if i%17 and abs(value(a)-value(b))>=.045][:32]
            d = vision.direction([vec[a]-vec[b] for a,b in lessons])
            valid = [(a,b) for i,(a,b) in enumerate(test) if i%17 and abs(value(a)-value(b))>=.045]
            hits = sum(max(g,key=value) in sorted(g,key=lambda k:-float(vec[k]@d))[:3] for g in galleries)
            row = {"lessons":len(lessons),"eligible":len(valid),"skips":6,"ties":90-len(valid),
                   "top3":hits/len(galleries),"margins":{}}
            for margin in ([vision.MARGIN if name=="grid" else layout.MARGIN] if final else TRIALS):
                correct = issued = 0
                for a,b in valid:
                    pick = vision.compare(vec[a],vec[b],d,margin)
                    if pick=="defer":
                        continue
                    issued += 1
                    correct += pick==("A" if value(a)>value(b) else "B")
                    assert pick!=vision.compare(vec[b],vec[a],d,margin)
                row["margins"][margin] = dict(agreement=correct/issued if issued else None,
                                               coverage=issued/len(valid),issued=issued,correct=correct)
            results[target]=row
        report["models"][name] = dict(results=results,bytes=next(iter(vec.values())).nbytes,
                                      median_ms=float(np.median(timings[name])),p95_ms=float(np.percentile(timings[name],95)))
    if not final:
        # Predeclared rule: highest mean agreement at >=70% coverage in both briefs.
        results = report["models"]["pca"]["results"]
        viable = [m for m in TRIALS if all(r["margins"][m]["coverage"]>=.70 for r in results.values())]
        report["selected"] = max(viable,key=lambda m:sum(r["margins"][m]["agreement"] for r in results.values()),
                                 default=TRIALS[0])
    return report


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--final",action="store_true")
    print(json.dumps(run(parser.parse_args().final),indent=2))
