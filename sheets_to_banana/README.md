# sheets_to_banana

## What it does

Converts samba percussion notes in custom table-based format (see [template](https://docs.google.com/spreadsheets/d/1NL_UpLsLf1YSnPphxxP7Mdu-IdTzckSYDjZsCih0LCw/edit?gid=991712970#gid=991712970)) from Google Sheets into a [BananaDrum](https://bananadrum.net) link.

❓ Something not working? See the [FAQ](FAQ.md).


## How to use it

Before using sheets_to_banana, make sure you satisfy the [prerequisites](https://github.com/bruno-ritmista/samba/blob/main/sheets_to_banana/README.md#prerequisites).

### Option 1 (recommended for most users): Run on your internet browser

Open the [sheets_to_banana web page](https://bruno-ritmista.github.io/samba/sheets_to_banana/) then follow the instructions on the screen.


### Option 2 (recommended for advanced users): Run as script on your computer

Clone the [repository](https://github.com/bruno-ritmista/samba) and navigate to it:

```bash
git clone https://github.com/bruno-ritmista/samba.git
cd samba
```

**Option 2.1 — Run directly from the repository root (no install required):**

```bash
pip install -r sheets_to_banana/requirements.txt
python sheets_to_banana <sheets_url> [--break INDEX] [--tempo BPM]
```

**Option 2.2 — Install the package, then run as a module:**

```bash
pip install sheets_to_banana/
python -m sheets_to_banana <sheets_url> [--break INDEX] [--tempo BPM]
```

**Arguments:**
- `<sheets_url>` — Public Google Sheets URL (anyone-with-link access)
- `--break INDEX` — Which break to encode (1-based; default: all)
- `--tempo BPM` — Tempo in BPM (default: 120)

**Example:**
```bash
python sheets_to_banana https://docs.google.com/spreadsheets/d/ABC123/edit --break 1 --tempo 110
```

The script prints the BananaDrum URL to stdout.

## Prerequisites

**Option 1 (recommended for most users): Run on your internet browser:**
- A modern browser (Chrome, Firefox, Safari, or Edge).
- A Google Sheet in the expected notation format, shared as "Anyone with the link" — start from the [template sheet](https://docs.google.com/spreadsheets/d/1NL_UpLsLf1YSnPphxxP7Mdu-IdTzckSYDjZsCih0LCw/edit?gid=991712970#gid=991712970) and copy it into your own Drive. You need a Google account to create a sheet, but not to convert one.

**Option 2 (recommended for advanced users): Run as script on your computer:**
- Python ≥3.11
- git
- pip
- A Google Sheet in the expected notation format, shared as "Anyone with the link" — start from the [template sheet](https://docs.google.com/spreadsheets/d/1NL_UpLsLf1YSnPphxxP7Mdu-IdTzckSYDjZsCih0LCw/edit?gid=991712970#gid=991712970) and copy it into your own Drive.

## Working on the web page

The page is in [`site/`](../site) and runs the code in `src/` in the browser. See the [deployment document](docs/deployment-plan.md) for how it works. To preview it, run this from the repository root, then open http://localhost:8000/sheets_to_banana/:

```bash
python scripts/build_site.py
python -m http.server -d _site
```

In the preview, `main` in the branch selector is the code in your checkout, not the `main` branch. Run the build again after each change.

To run the browser tests, which need Google Chrome:

```bash
pip install pytest playwright requests
pytest site/tests -v
```

## Reported bugs

The reported bugs for sheets_to_banana can be found [here](https://github.com/bruno-ritmista/samba/issues?q=is%3Aissue%20state%3Aopen%20project%3Abruno-ritmista%2F2%20label%3Abug). 


## Requested features

The requested features for sheets_to_banana can be found [here](https://github.com/bruno-ritmista/samba/issues?q=is%3Aissue%20state%3Aopen%20label%3Afeature%20project%3Abruno-ritmista%2F2). 