# 03 / Design Pick · Product and engineering plan

## The product bet

A designer selecting covers for a quiet client workshop also works on a lively event series. A good workshop cover can be a poor poster. Give each brief its own comparison history and learn a direction from a few deliberate choices. The designer keeps final control.

**Signature interaction** · Compare the same designs in two briefs, choose contrasting winners and inspect where the identical asset lands. Remove one lesson in the deck brief. Its ranking changes while the event brief retains every score.

**Primary success measure** · On a new design family, how often does the designer's favorite appear among the top three? Measure pairwise agreement and coverage alongside this result. A good pair predictor can still choose a weak shortlist.

## Screens and states

| Screen | Interaction | Important edge case |
|---|---|---|
| Compare | Choose a brief and click a layout. Check Teach this choice for that pair only. | The first two fixtures open in randomized positions. Later reviews prioritize unseen uncertain pairs. Tie and skip never train. |
| Shortlist | Sort on the brief's direction, filter to untaught images and compare two selected cards. | With zero lessons, show library order. One or two give a provisional order. Close neighbors carry a warning. |
| History | Inspect the displayed pair, answer and original forecast. Withdraw a lesson. | Warm-up and close comparisons have no predicted winner. Withdrawal preserves the response. |
| Library controls | Add a PNG or JPEG with a family ID. Remove an image. | Removing an image deletes associated reviews and all cached vector versions in that brief. |
| Export | Save an offline HTML review sheet after three lessons. | It embeds up to three top-ranked source images. Sharing the sheet shares those files, potentially including image metadata. |

## Trace one image

1. `studio.add` validates the brief and file, then saves its original bytes and MIME type in SQLite. Use at most 8 MB and 16 megapixels. `vision.decode` prepares an RGB view, respects orientation and composites transparency on white.
2. `vision.encode` reduces the image to 120 × 80 pixels. It records three mean RGB values, color deviations in 24 grid cells and edge energy in the same cells. That gives 3 + 72 + 24 = 99 numbers. This fixed descriptor recognizes coarse layout and color. It cannot read the design brief or judge the meaning of text.
3. The feature cache uses image ID and encoder version. An unknown version triggers fresh extraction. `review` stores the randomized A and B IDs, display time, hidden forecast, first answer and opt-in flag.
4. For every taught choice, subtract the rejected vector from the preferred vector. Normalize the average. A zero direction gives equal scores. Project each image onto this direction to sort it. Absolute pair gaps below 0.12 defer. These are relative scores within one brief.
5. `studio.gallery` recomputes the direction from the remaining rows each time. `studio.present` checks all possible pairs in this small collection. For larger libraries, examine adjacent scores first and add a small exploration sample.

## Rebuild it to learn

| Issue | Build it yourself | Done when |
|---|---|---|
| DP-01 · Input | Store image bytes, a brief and a family. Import two variants of one design. | A corrupt file fails cleanly. An image from another brief cannot enter a pair. |
| DP-02 · Review | Randomize display order and persist it before showing a pair. | Reversing left and right preserves the preferred image identity. |
| DP-03 · Baseline | Use only mean color. Teach three pairs and rank new images. | Two identical color histograms expose the limits of the baseline. |
| DP-04 · Spatial features | Add grid deviations and edge energy. Version the cache. | A version change produces fresh features. Removing an image cleans up every version. |
| DP-05 · Audit | Replay both synthetic experiments and test withdrawal. | Explain the color shortcut and show one top-three result that fails to improve. |

## Review workflows

Blind review exports 4–64 designs from families never taught in this brief. The return file contains only ordered random IDs. A one-use snapshot binds those IDs to the brief and the candidate set, and stores the ranking at export. Membership changes require a new sheet. Legacy A/B decisions count as exposure because withdrawal history was unavailable. Completed results stay separate from lessons. The sheet strips file metadata, but visible content may identify the creator.

### Original roadmap

**First exercise · Pin the runner-up.** On a pair with a score gap below 0.12, display both images together as a pending decision in Shortlist. Ask the designer to choose or retain a tie. Test that a tie leaves all scores unchanged.

**Portfolio feature · Blind client review.** Export a separate unranked sheet with randomized identifiers and no model scores. Let a reviewer return only their ordered IDs. Validate the brief, candidate set and membership of every returned ID. Keep these judgments in an evaluation table separate from lessons. Compute favorite-in-top-three on untouched families.

**Research step · Replace the encoder.** Implement a second `encode(image)` with frozen learned features. Select an exact source revision and record its model and asset terms before distributing anything. Preserve the 99-number baseline, use a distinct cache version, tune margins on development families and compare held-out family performance, latency and cache size.

## Review questions

- Why is a winner-minus-loser vector different from simply averaging winners?
- How can background color accidentally stand in for layout style?
- Why does excluding individual images from training still allow leakage through their siblings?
