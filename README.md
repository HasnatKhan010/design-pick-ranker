# Design Pick

[![CI](https://github.com/HasnatKhan010/design-pick-ranker/actions/workflows/checks.yml/badge.svg)](https://github.com/HasnatKhan010/design-pick-ranker/actions/workflows/checks.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![Pillow + NumPy](https://img.shields.io/badge/vision-Pillow%20%2B%20NumPy-4B8BBE)
![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)

Learn a different visual direction for every brief and export a three-image review sheet.

**Pillow · NumPy · SQLite · FastAPI** · Local single-user application · Python 3.12

![Design Pick main screen](docs/home.png)

[Product blueprint and learning issues](docs/BLUEPRINT.md) · [Measured results](docs/BENCHMARK.md) · [Machine-readable report](docs/results.json)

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

## Try it

1. In **Client decks**, look for a quiet layout. Check **Teach this choice** and click the image. Repeat for at least three different pairs. Consent resets after each response.
2. Open **Shortlist**. Filter to untaught images or select two to compare. Try **Export top three** to create a standalone offline review sheet.
3. In **Event posters**, teach contrasting choices. Notice how the same sample art can move up or down across briefs.
4. In **History**, withdraw a lesson. Remove an image from Shortlist to delete its associated reviews and cached features. See [sample provenance and font setup](samples/PROVENANCE.md).

![Shortlist with scores and family labels](docs/gallery.png)

[Watch the 14-second walkthrough](docs/walkthrough.gif) · The recording steps through three teaching choices, a ranked gallery and the lesson history.

**Optional handoff** · Open **Brief notes** and choose the Tradeoff Lab export or [a sample decision](samples/choice.json). Text guides your judgment. Only the pair choices you teach affect the ranker.

## Learn from the code

Read `vision.py` for fixed 99-number descriptors and `studio.py` for order logging, lesson withdrawal and ranking. `artwork.py` generates the geometric test images. See the font requirements before running `evaluate.py`.

**First exercise · Run the benchmark with and without `--confounded`. Explain how a color shortcut can make the simpler model look unusually strong.**

Run these commands in the activated environment. Tests and evaluation use disposable data and leave your journal or library untouched.

```sh
python -m unittest discover -s tests -v
python evaluate.py
```

## License

Licensed under the [MIT License](LICENSE).

## Storage and limits

The first launch creates `data/studio.sqlite3`. Set `STUDIO_DB` to another new path before launch for a separate practice database. Stop the server before copying a database. The data folder is ignored by Git. A downloaded handoff is an independent copy and may contain private material.

This is a working learning project for one trusted local user with a small collection. Keep it on loopback. It has no account system, multi-user permissions, encrypted storage or deployment configuration. Results in this repository come from fictional examples. No user study has been run.
