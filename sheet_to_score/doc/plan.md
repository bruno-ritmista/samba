# sheets_to_score — Design Plan

Reads percussion notes from a Google Sheet in a custom
table-based format, converts them to ABC notation, renders
a traditional percussion music score, and produces a
downloadable PDF.

## Overview

A single shared Colab notebook (opened via a link), similar to
sheets_to_banana/deployment/sheets_to_banana.ipynb — paste the
Sheet URL, run the cell, download the PDF. No Google auth, no
writing back to the Sheet or Drive (kept out of scope; see
"Future ideas").

```
Google Sheet (one tab, public/link-shareable)
  → fetch.py     fetch_csv()        downloads CSV (copied from sheets_to_banana)
  → parse.py     parse_sheet()      CSV → Break objects, Z-pattern stitched (copied)
  → keywords.py  expand_keywords()  levada/virada/dobra/corte/subida (copied, used inside parse.py)
  → mapping.py   map_break_to_abc() note chars/instruments → ABC pitches + noteheads (new)
  → render.py    render_pdf()       writes .abc, invokes abcm2ps + Ghostscript → PDF (new)
  → __main__.py                     CLI entry point
```

`fetch.py`, `parse.py`, `keywords.py` are copied/adapted
verbatim from `sheets_to_banana/src/` — no cross-package
import, self-contained, same as the sibling tools in this repo.
Both consume the identical CSV → `Break` shape, so no changes
are expected beyond the copy.

## Trigger flow

1. User opens the Colab notebook link
2. User pastes the Sheet URL into the notebook param and runs the cell
3. Notebook reads notes from the Sheet URL, converts to ABC, renders to PDF, offers it for download

## Rendering parameters

- Layout: continuous flow, all breaks stacked vertically
  with titles, single page
- Page format: screen-optimised (tall custom page, not A4) —
  not paginated
- One PDF produced per Sheet (no PNG — see "Future ideas")
- No tempo marking — tempo only matters for BananaDrum
  playback, not a printed score, so it's dropped entirely
  (no `Q:` field, no tempo param)
- No break selection — always renders all breaks together, in
  one continuous document

These are hardcoded for now and will be revisited during
validation.

## Rendering engine

`abcm2ps` (ABC → PostScript) + `Ghostscript` (PostScript → PDF),
apt-installed in Colab. No code in this repo has driven these
before (the sibling tools are pure pip, no apt dependency), so
validating the apt-install and a minimal percussion render is
the very first increment — not something to discover four
increments in. If that spike fails or proves impractical,
reconsider the engine (LilyPond and Verovio are the next
candidates) before continuing.

**Increment 1 result (validated locally, abcm2ps 8.14.18 +
Ghostscript 10.02.1):** the pipeline renders a legible PDF.
`heads=<name>` in `%%map` does **not** accept built-in keywords
like `normal`/`triangle`/`cross`/`diamond` — every value tried
failed with a PostScript `/undefined` error at the `gs` step.
Custom noteheads require hand-drawn PostScript, registered via
`%%beginps nosvg ... %%endps` as a procedure whose name matches
`heads=`, e.g.:
```
%%beginps nosvg
/accent{1.2 SLW M -2.4 4.8 RM 2.4 8.0 RL 2.4 -7.4 RL -1.0 0.0 RL -1.8 6.4 RL stroke}!
%%endps
%%map drum ^c heads=accent print=c
%%voicemap drum
```
So Increment 5 needs one small hand-written PS proc per notehead
type (accent, ghost, open, muted, rim, buzz, slap) instead of a
simple keyword lookup — more PostScript, but the same overall
approach; no need to reconsider the engine.

## Dependencies (installed at Colab runtime)

- `abcm2ps` (ABC → PostScript)
- `ghostscript` (PostScript → PDF)
- Whatever `fetch.py` already needs at runtime in
  `sheets_to_banana` (check its `requirements.txt` when copying
  the file over)

No `gspread`, no `google-auth` — there's no Sheets write-back.

---

## Increments

### Increment 1 — Validate the rendering engine (do this first)

In a throwaway Colab cell (or locally if `apt-get`/`abcm2ps`/
`ghostscript` are available), confirm
`apt-get install -y abcm2ps ghostscript` succeeds, then
hand-write a trivial two-note percussion ABC file (`clef=perc`,
one instrument, a couple of note chars using a candidate
notehead-customization syntax — `%%map` drum-map directives or
`U:` user-defined symbols) and confirm it renders to a legible
PDF via:
```
abcm2ps input.abc -O output.ps
gs -dBATCH -dNOPAUSE -sDEVICE=pdfwrite -sOutputFile=output.pdf output.ps
```
This also locks the exact ABC notehead-customization syntax to
use in Increment 4 — don't assert one before this spike
confirms it works.

### Increment 2 — Colab notebook skeleton

A notebook stored at `sheets_to_score/deployment/`, mirroring
`banana_to_pdf/deployment/banana_to_pdf.ipynb`'s simple
single-form-cell pattern (one `sheets_link` param — no
break/tempo fields, per the rendering parameters above):
- Clones this GitHub repo
- Installs apt (`abcm2ps`, `ghostscript`) and pip dependencies
- Calls the pipeline to convert sheet notes to a PDF
- Outputs success/error status to the user, offers the PDF for
  download

The notebook contains no source logic — only orchestration
calls to the modules below.

### Increment 3 — read sheet

Reads notes from the Sheet URL. One URL = one tab's CSV export,
same as `sheets_to_banana`'s `fetch_csv` (no multi-tab
scanning). Copy `fetch.py` from `sheets_to_banana/src/`.

### Increment 4 — parse sheet notes

Parses CSV content from one sheet into a list of `Break`
objects. Each `Break` has:
- A title (derived from the sheet tab name or table header)
- A dict mapping instrument name → flat list of note
  characters at 16th-note resolution
- Bar count

Handles the Z-pattern layout (bars 1–4, then 5–8, …),
stitching them into a single flat sequence per instrument.

Copy `parse.py` and `keywords.py` from `sheets_to_banana/src/`
(the latter is used internally by `parse.py` for
levada/virada/dobra/corte/subida expansion).

### Increment 5 — convert sheet notes to ABC

Translates parsed instrument names and note characters into
ABC notation equivalents:
- Assigns each instrument a fixed staff line position. Default
  top-to-bottom order (propose, tune later against a real
  render): Agogô, Chocalho, Tamborim, Repinique, Caixa, Timbau,
  High Surdo, Mid Surdo, Low Surdo.
- Assigns each note character a notehead type and ABC pitch.
  Start from `sheets_to_banana`'s per-instrument note-char
  tables (`_AGOGO`, `_CHOCALHO`, `_REPIQUE`, `_CAIXA`,
  `_TIMBAU`, `_HIGH_SURDO`/`_LOW_SURDO`/`_MID_SURDO` in
  `sheets_to_banana/src/mapping.py`) as the note-char
  classification, bucketed into notehead types (accent, ghost,
  open, muted, rim, buzz, slap). Propose a first-draft table;
  it's expected to need tuning once a real render is seen.
- Handles the Surdo 1a/2a split into two voices (Low/Mid) —
  same split `sheets_to_banana/src/mapping.py`'s `map_break`
  already performs.
- Maps rests and unknown/skip characters to ABC rests (`z`).
- Skips polyrhythm (6/8) groups for v1 — render as rests across
  their span, log a warning per skipped group. (Future idea:
  ABC triplet translation.)

Assembles the full ABC string for all breaks in the Sheet: one
`X:` index + `T:` title per break, `%%score` grouping all
voices with barlines joined, `M:4/4`, 16th-note resolution, no
`Q:` tempo field. `clef=perc` per voice.

Instrument-to-staff-position mapping is defined as constants
and will be tuned during validation.

**Increment 5 result (validated end-to-end, real CSV → parse_sheet
→ map_break_to_abc → abcm2ps → gs → PDF):** abcm2ps aborts the
*entire* render with `Internal error: Too many voices per staff`
once more than 4 voices share one `%%score` group **and** any of
them use a per-voice `%%map` — confirmed by bisection (4 works, 5
fails; without maps even 6 plain voices were fine, so the cap is
specific to maps). With up to 9 instruments, `mapping.py` chunks
voices into multiple `%%score` staff groups of at most 4
(`%%score (1 2 3 4) (5 6 7 8) (9)`) — barlines still stay joined
across the whole system regardless of how many groups it's split
into, so this doesn't violate the "grouping all voices with
barlines joined" goal above.

### Increment 6 — render ABC notes to PDF

Writes the assembled ABC string to a temp `.abc` file and runs
the rendering pipeline validated in Increment 1:
```
abcm2ps input.abc -O output.ps
gs -dBATCH -dNOPAUSE -sDEVICE=pdfwrite -sOutputFile=output.pdf output.ps
```
Page/layout directives (`%%pagewidth`, `%%staffsep`, `%%scale`)
are hardcoded for screen-optimised single-page output.

Produces one output file: `<sheet_title>.pdf`.

All intermediate files are written to the Colab session's
temp directory.

### Increment 7 — `__main__.py` + packaging

CLI mirroring `sheets_to_banana`/`banana_to_pdf`:
`python -m sheets_to_score <sheets_url> [-o out.pdf]`. Pipeline:
`fetch_csv` → `parse_sheet` → convert all breaks to ABC →
`render_pdf`. Errors caught and logged, not raised as
tracebacks (same pattern as both sibling tools).

## Future ideas
- Render polyrhythm (6/8) groups as ABC triplets instead of skipping them
- Produce a PNG in addition to the PDF
- Write ABC notes to the Google Sheet to enable manual editing
- Render ABC notes from the sheet (after manual editing)
- Embed rendered ABC notes inside the Google Sheet
