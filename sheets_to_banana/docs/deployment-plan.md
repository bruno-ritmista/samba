# Sheets-to-Banana Deployment

## Goal

Non-technical users convert a Google Sheet into BananaDrum links on a web page, without an account or installation:
https://bruno-ritmista.github.io/samba/sheets_to_banana/

## Constraints

- Free hosting, minimal setup and maintenance
- Errors are shown as friendly messages, never as a Python traceback

## How it works

The page is static and hosted on GitHub Pages. There is no server: the Python code runs in the user's browser through [Pyodide](https://pyodide.org).

1. When the page opens, it loads Pyodide and `requests` from the jsDelivr CDN, and the converter's code from the site itself.
2. The user pastes a sheet link and clicks Convert.
3. The browser downloads the sheet directly from Google's public CSV export. The sheet must be shared as "Anyone with the link".
4. The same modules as in the command-line tool turn it into links.

| File | Role |
|---|---|
| `site/index.html` | Home page, links to each tool |
| `site/assets/` | Shared style, logo and fonts |
| `site/sheets_to_banana/index.html` | The tool's page, with its JavaScript |
| `site/sheets_to_banana/convert.py` | Turns the form fields into the text shown on the page |
| `site/tests/test_site.py` | Browser tests |
| `scripts/build_site.py` | Copies `site/` to `_site/` and adds `sheets_to_banana/src/` as a zip |
| `.github/workflows/pages.yml` | Tests and publishes |

## Publishing

`pages.yml` runs the browser tests on pull requests that change the site or the converter. After a merge to `main` it runs them again and publishes. It can also be started by hand from the Actions tab.

The repository setting Settings → Pages → Source must be "GitHub Actions".

**Updating Pyodide:** change the version in the `PYODIDE` address in `site/sheets_to_banana/index.html`. The version is pinned so that a new release can't break the page unnoticed.

## Branch selector

Under "Advanced", testers can run the converter's code from another branch. This changes the Python code in `sheets_to_banana/src/`, not the page or `convert.py`.

- `main` is the code published with the page and needs no request to GitHub.
- Other branches are read through the GitHub API, which allows 60 requests per hour and address. The list is therefore only loaded when "Advanced" is opened.

## Known limitations

| Limitation | Status |
|---|---|
| The browser blocks the sign-in redirect of a private sheet, which looks the same as any other blocked connection. | The page reports "doesn't look public" for both, and checks separately for being offline. |
| The page freezes briefly while the sheet downloads. | Accepted. "Converting…" is shown first. |
| The page depends on jsDelivr and on Google's CSV export. | Accepted. If the export changes, `fetch.py` needs updating. |
