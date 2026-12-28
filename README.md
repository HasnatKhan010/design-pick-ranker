# Design Pick

**[Open Fieldwork Studio](https://fieldwork-studio-hk.vercel.app/)** · [Workspace guide](https://github.com/HasnatKhan010/briefshelf-search/tree/main/cloud)

Sign in with a synced passkey, open Design Pick, and wait for **Synced** before leaving. To collaborate, create a separate workspace under **New workspace → Manage team** and share a single-use invitation. Editors can change all three tools. The GitHub Pages demo is separate and resets on reload.

[![CI](https://github.com/HasnatKhan010/design-pick-ranker/actions/workflows/checks.yml/badge.svg)](https://github.com/HasnatKhan010/design-pick-ranker/actions/workflows/checks.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![Pillow + NumPy](https://img.shields.io/badge/vision-Pillow%20%2B%20NumPy-4B8BBE)
![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)

**[Open the live demo](https://hasnatkhan010.github.io/design-pick-ranker/)** · [Watch a walkthrough](docs/walkthrough.gif) · [Benchmarks](docs/BENCHMARK.md) · [Blueprint](docs/BLUEPRINT.md)

Which cover fits a client presentation? Would you pick the same one for a festival poster? Compare two designs at a time, teach a preference for each brief, then see how well your shortlist matches an independent review.

![Two original covers, Forma and Pulse, in the comparison workspace](docs/home.png)

**The demo resets on reload.** Images and choices stay in the current tab. Keep it open until you import a returned ranking. For a persistent library, [run locally](#run-locally). Browser resizing can produce slightly different features from Pillow for new uploads.

## Shared design library

In a connected workspace, **First brief** starts empty. Import artwork in **Proofs**, check the images to share, and add captions. Teammates in that workspace share the original uploads, brief notes, selections, captions, answered comparisons, encoder choice and blind review records. A taught comparison affects the whole brief. Browsing a pair alone creates no shared review.

Share a downloaded proof with an outside client who only needs the selected previews. Giving a client workspace access exposes other briefs and the original uploads. The standalone trial and local app keep their previous storage behavior.

After building the web app, run `python adapter_check.py` to test two browser clients, image restoration and malformed updates using a local stand-in for the cloud transport.

## [Send a client proof and collect revision notes](https://hasnatkhan010.github.io/design-pick-ranker/#proofs)

Open **Proofs** in a new brief. Import up to 24 PNG or JPEG files per batch and set a shared family for variants. Pick up to 24 designs, write captions and export a self-contained HTML file. The client can approve, revise or pass on each design and return feedback.txt. Previews flatten transparency on white at up to 1440 pixels. This named review is separate from blind testing and training. Outside a connected workspace, selections and captions last until reload. Check names and artwork before sharing.

## Try a complete review

1. In **Client decks**, open **Shortlist**. Select Forma and Pulse, then **Compare selected**. Turn on **Teach this choice** and choose Forma. The switch resets after every pair.
2. Repeat with Forma over Orbit, then Orbit over Pulse. Use **A** or **B** to pick a side, **T** to tie and **S** to skip. Positions change between comparisons.
3. Return to **Shortlist** for an initial ranking. Expand close decisions to compare again or keep a tie. **Export top three** saves a standalone HTML sheet with scores.
4. Open **Blind review** and choose **Export blind sheet**. These three lessons leave five sample designs from untouched families. The reviewer opens the HTML offline, clicks every design from favorite to least favorite and downloads the ranking.
5. Import the returned JSON in the same brief. The app checks the ordered IDs against the saved sheet and reports whether the favorite made the predicted top three. Review results stay separate from lessons.
6. Withdraw a lesson in **History** or switch to **Event posters** to try a different direction. Withdrawal updates the ranking. A family used for training stays excluded from future blind tests.

![Shortlist showing scores, family labels and close decisions](docs/gallery.png)

Blind review needs at least three lessons and 4–64 eligible images. Give related variations the same family label. Each sheet shuffles the artwork and replaces filenames with random codes. The artwork itself can still identify its creator. Only share material you have permission to distribute.

**Coming from Tradeoff Lab?** Open **Brief notes** and import your decision JSON or [try the sample](samples/choice.json). The text guides your judgment. Only choices you explicitly teach affect the model.

## What shipped in 1.0

| Change | Pull request |
| --- | --- |
| Close decisions, ties and skips | [#1](https://github.com/HasnatKhan010/design-pick-ranker/pull/1) |
| Blind review, snapshot validation and separate evaluation history | [#2](https://github.com/HasnatKhan010/design-pick-ranker/pull/2) |
| Per-brief encoder selection and held-out comparison | [#3](https://github.com/HasnatKhan010/design-pick-ranker/pull/3) |
| Responsive workspace, live demo and browser checks | [#4](https://github.com/HasnatKhan010/design-pick-ranker/pull/4) |

## How the ranking works

Each brief learns its own direction from the differences between chosen and rejected images. Scores compare designs within that brief. Small gaps are flagged for another look. The local cache keys features by image and encoder version.

**Grid & edges** remains the default. It describes color and structure with 99 numbers. **Learned layout** combines a frozen PCA projection trained on 512 original procedural layouts with color. Switch between them in Shortlist.

On held-out synthetic pairs, Learned layout improved deck agreement from 77.4% to 82.4% but reduced poster agreement from 79.7% to 65.7%. Grid & edges placed the favorite in the top three more often for both briefs. Agreement counts only pairs above each confidence threshold. See the [coverage, latency and gallery results](docs/BENCHMARK.md) and [raw comparison](docs/encoders.json). These are scripted experiments. No human study has been run.

## Run locally

Open a terminal inside this repository. Create a virtual environment once.

```sh
python -m venv .venv
```

Activate with `source .venv/bin/activate` on macOS or Linux, or `.venv\Scripts\Activate.ps1` in Windows PowerShell. If your system uses `python3`, use it to create the environment.

```sh
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8103
```

Open [the app](http://127.0.0.1:8103/) or inspect [the local API](http://127.0.0.1:8103/docs). Press Ctrl+C to stop. The app requires no API key or remote model. Installing dependencies normally requires internet access.

The first launch creates `data/studio.sqlite3`. Set `STUDIO_DB` before launch for a separate database. Stop the server before copying the file. Keep the API on loopback for one trusted user. It has no authentication or storage encryption. Downloaded exports remain separate copies.

## Verify the build

Run in the activated environment. See [artwork, checkpoint and font provenance](samples/PROVENANCE.md) for benchmark prerequisites.

```sh
python -m unittest discover -s tests -v
python evaluate.py
python evaluate.py --confounded
python compare_encoders.py --final
python build_demo.py
python -m pip install playwright
python -m playwright install chromium
python browser_check.py --local
```

The browser checks exercise the static build and a disposable SQLite library. GitHub Pages publishes the generated `_site` directory from main after the browser workflow passes.

## License

[MIT](LICENSE) · Instrument Sans is bundled under the [SIL Open Font License](web/OFL.txt).
