"""Runs in the browser (Pyodide): turns the form fields into the text shown on the page.

Lives here and not in the sheets_to_banana package, so that the branch selector
also works with branches that don't have this file.
"""

import contextlib
import importlib
import io
import logging
import re
import sys
import traceback


class _FriendlyFormatter(logging.Formatter):
    def format(self, record):
        prefix = "⚠️  " if record.levelno == logging.WARNING else ""
        return prefix + record.getMessage()


def use_code(folder: str) -> None:
    """Make the next conversion import sheets_to_banana from this folder.

    Called before every conversion, also for an unchanged folder: the package
    logs each unsupported note only once per import.
    """
    global _code_folder
    if _code_folder in sys.path:
        sys.path.remove(_code_folder)
    sys.path.insert(0, folder)
    _code_folder = folder
    for name in list(sys.modules):
        if name.split('.')[0] == 'sheets_to_banana':
            del sys.modules[name]
    importlib.invalidate_caches()


_code_folder = None


def convert(sheets_link: str, break_number: str, tempo: str) -> str:
    """Return the links, warnings and errors for one sheet as text. Never raises."""
    out = io.StringIO()
    handler = logging.StreamHandler(out)
    handler.setFormatter(_FriendlyFormatter())
    package_logger = logging.getLogger("sheets_to_banana")
    package_logger.handlers[:] = [handler]
    package_logger.propagate = False
    package_logger.setLevel(logging.WARNING)

    with contextlib.redirect_stdout(out):
        try:
            _run(sheets_link, break_number, tempo)
        except Exception:
            traceback.print_exc()  # browser console only
            print("❌ Something went wrong while converting this sheet. "
                  "Please check that the sheet has the expected format.")
    return out.getvalue()


def _clean_break_name(name):
    cleaned = re.sub(r'\s*\(.*\)\s*$', '', name).strip()
    cleaned = re.sub(r'(?i)\s*[-\s_]*banana[-\s_]*drum[-\s_]*', '', cleaned).strip(' \t-_')
    return cleaned


def _run(sheets_link, break_number, tempo):
    val = sheets_link.strip()
    if not val:
        print("Paste a Google Sheets link in the field above, then click Convert.")
        return

    if re.search(r'/spreadsheets/d/([a-zA-Z0-9_-]+)', val):
        full_url = val
    elif re.fullmatch(r'[a-zA-Z0-9_-]+', val):
        full_url = f"https://docs.google.com/spreadsheets/d/{val}"
    else:
        print("❌ That doesn't look like a Google Sheets link. "
              "Please copy the link from the sheet and try again.")
        return

    break_number = break_number.strip()
    try:
        brk_num = int(break_number) if break_number else None
    except ValueError:
        print("❌ Break number must be a number (e.g. 1). "
              "Leave the field empty to convert all breaks.")
        return

    tempo_clean = re.sub(r'(?i)\s*bpm\s*', '', tempo).strip()
    try:
        tempo_int = int(tempo_clean)
    except ValueError:
        print("❌ Tempo must be a number (e.g. 120 or \"120 bpm\"). Please fix the Tempo field and try again.")
        return

    # Imported here, not at the top, so that a branch switch takes effect.
    try:
        from sheets_to_banana.fetch import fetch_csv
        from sheets_to_banana.parse import parse_sheet
        from sheets_to_banana.mapping import map_break, trim_empty_bars
        from sheets_to_banana.encode import encode_url
    except ImportError:
        print("❌ The conversion tool failed to load. Please reload the page and try again.")
        return

    try:
        csv_text = fetch_csv(full_url)
    except Exception as e:
        print(f"❌ {e}")
        return

    breaks = parse_sheet(csv_text)
    if not breaks:
        print("❌ No breaks found in the sheet. "
              "Please check that the sheet has the expected format.")
        return

    if brk_num is None:
        selected = list(enumerate(breaks, start=1))
    elif brk_num < 1 or brk_num > len(breaks):
        print(f"❌ Break {break_number} not found. "
              f"This sheet has {len(breaks)} break(s): 1–{len(breaks)}. "
              f"Leave the field empty to convert all breaks.")
        return
    else:
        selected = [(brk_num, breaks[brk_num - 1])]

    for num, brk in selected:
        tracks = map_break(brk)
        if not tracks:
            print(f"⚠️  Break {num} \"{brk.name}\" has no recognised instruments — skipped.")
            continue

        trim = trim_empty_bars(tracks)
        if trim.all_empty:
            print(f"⚠️  Break {num} \"{brk.name}\" — all bars empty, skipped.")
            continue
        tracks = trim.tracks

        n_bars = max(len(t.notes) for t in tracks) // 16
        clean_name = _clean_break_name(brk.name)
        url = encode_url(tracks, tempo=tempo_int, n_bars=n_bars, title=clean_name)

        # The page shows the address as a link with the text "BananaDrum link".
        print(f"✅ {url} for \"{clean_name}\" ({n_bars} bars, {len(tracks)} instruments)")
        print()
