# Visual ranking report

Run `python evaluate.py` after installing the [fixture fonts](../samples/PROVENANCE.md). The fixed margin is 0.12. Seed 204 creates 18 named families with four variants per family. Families 0–11 are available for teaching. Families 12–17 stay unseen. Each palette and motif within a family is paired with both a compact and an oversized layout.

One script favors bright compact decks. The other prefers warm oversized posters. Labels come from the layout recipe and mean pixels. Both feature methods see the same allowed comparisons. Of 96 held-out pairs per brief, decks have 74 eligible, 16 tied and 6 skipped. Events have 86 eligible, 4 tied and 6 skipped. The left baseline always chooses A and uses the original shuffled order in the gallery.

**Agreement** measures correctness on issued predictions. **Coverage** divides issued predictions by eligible pairs. **Top 3** checks whether the scripted favorite is in the first three among eight candidates across 32 shuffled shortlists. These shortlists reuse held-out assets.

| Brief | Lessons | Model | Agreement | Coverage | Top 3 | Deferred |
|---|---:|---|---:|---:|---:|---:|
| decks | 1 | left | 56.8% | 100.0% | 15.6% | 0 |
| decks | 1 | colour | 71.7% | 81.1% | 96.9% | 14 |
| decks | 1 | spatial | 91.9% | 83.8% | 96.9% | 12 |
| decks | 3 | colour | 72.9% | 79.7% | 96.9% | 15 |
| decks | 3 | spatial | 74.1% | 78.4% | 65.6% | 16 |
| decks | 8 | colour | 71.7% | 81.1% | 96.9% | 14 |
| decks | 8 | spatial | 80.6% | 83.8% | 81.2% | 12 |
| decks | 16 | colour | 73.3% | 81.1% | 96.9% | 14 |
| decks | 16 | spatial | 86.4% | 89.2% | 90.6% | 8 |
| decks | 32 | colour | 73.3% | 81.1% | 96.9% | 14 |
| decks | 32 | spatial | 91.2% | 91.9% | 96.9% | 6 |
| events | 1 | left | 57.0% | 100.0% | 40.6% | 0 |
| events | 1 | colour | 56.2% | 74.4% | 56.2% | 22 |
| events | 1 | spatial | 81.9% | 83.7% | 93.8% | 14 |
| events | 3 | colour | 54.8% | 72.1% | 53.1% | 24 |
| events | 3 | spatial | 61.8% | 79.1% | 53.1% | 18 |
| events | 8 | colour | 65.7% | 77.9% | 84.4% | 19 |
| events | 8 | spatial | 80.8% | 84.9% | 65.6% | 13 |
| events | 16 | colour | 61.8% | 79.1% | 59.4% | 18 |
| events | 16 | spatial | 85.3% | 79.1% | 100.0% | 18 |
| events | 32 | colour | 65.3% | 83.7% | 84.4% | 14 |
| events | 32 | spatial | 82.4% | 86.0% | 65.6% | 12 |

The one-lesson result is an offline diagnostic. The app labels the first two provisional and withholds pair forecasts until three. Both feature methods had zero inconsistent reversed calls. The fixed-side control reversed the chosen identity every time.

## A shortcut worth investigating

Run `python evaluate.py --confounded` to repeat the [first experiment](palette-confound.json). In that version, palette parity tracked compact versus oversized designs. At 32 event lessons color alone reached 93.0% agreement at 73.1% coverage. The balanced run makes each palette occur with both layouts. Color agreement drops to 65.3% at 83.7% coverage. The candidate pools differ between the two runs, so this comparison is diagnostic. Within each run all three methods see identical pairs.

The spatial descriptor improves pairwise agreement in both balanced briefs at 32 lessons. Yet the event color model puts the favorite in the top three more often. Pairwise accuracy alone cannot decide which model to ship for a gallery.

## Withdrawal and limits

In a separate four-lesson-per-brief check, the same Forma cover scores +0.614 for decks and −0.614 for events. Withdrawing the last deck lesson moves it to +0.449 and leaves every event score unchanged. The [full report](results.json) includes both ranking curves and the isolation check.

All scores use scripted judgments on original geometric examples. Shapes and palettes recur across families. A real client test should hold out complete source collections, use an independently ranked shortlist and report those results separately.
