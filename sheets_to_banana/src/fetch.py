"""Increment 1: Fetch CSV content from a Google Sheets URL.

Google Sheets can export any public sheet as CSV without an API key.
We just need to extract the spreadsheet ID (and optional sheet tab ID)
from the URL the user copies from their browser, then hit the export endpoint.
"""

import re
import sys

import requests

_NOT_PUBLIC = (
    "This sheet doesn't look public. In Google Sheets: "
    "File → Share → General access → 'Anyone with the link'."
)


def extract_sheet_info(url: str) -> tuple[str, str | None]:
    """Extract the spreadsheet ID and optional sheet tab gid from a Sheets URL.

    Supports the common URL formats:
      https://docs.google.com/spreadsheets/d/SHEET_ID/edit#gid=GID
      https://docs.google.com/spreadsheets/d/SHEET_ID/edit
      https://docs.google.com/spreadsheets/d/SHEET_ID/export?format=csv&gid=GID

    Returns:
        (sheet_id, gid) where gid may be None if not present in the URL.

    Raises:
        ValueError: if the URL does not look like a Google Sheets URL.
    """
    match = re.search(r'/spreadsheets/d/([a-zA-Z0-9_-]+)', url)
    if not match:
        raise ValueError(
            f"Not a valid Google Sheets URL: {url}. "
            "Copy the full link from your browser's address bar and try again."
        )

    sheet_id = match.group(1)

    # gid can appear after #, & or ? — e.g. #gid=0 or &gid=123
    gid_match = re.search(r'[#&?]gid=(\d+)', url)
    gid = gid_match.group(1) if gid_match else None

    return sheet_id, gid


def build_export_url(sheet_id: str, gid: str | None) -> str:
    """Build the CSV export URL for a Google Sheet.

    This URL works for any sheet shared as "anyone with the link can view".
    No API key or login required.
    """
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv"
    if gid is not None:
        url += f"&gid={gid}"
    return url


def fetch_csv(url: str) -> str:
    """Download the CSV content of a public Google Sheet.

    Args:
        url: Any Google Sheets URL (edit, share, or export link).

    Returns:
        The sheet content as a CSV string.

    Raises:
        ValueError: if the URL is not a Google Sheets URL.
        Exception: if the sheet can't be reached, or isn't shared publicly.
    """
    sheet_id, gid = extract_sheet_info(url)
    export_url = build_export_url(sheet_id, gid)
    try:
        response = requests.get(export_url, timeout=15)
    except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
        if sys.platform == "emscripten":
            # In a browser, the sign-in redirect of a private sheet is blocked and
            # looks like a connection error. The web page checks for being offline.
            raise Exception(_NOT_PUBLIC)
        raise Exception(
            "Could not reach Google Sheets — check your internet connection and try again."
        )
    response.raise_for_status()
    if "text/csv" not in response.headers.get("Content-Type", ""):
        # Google redirects private sheets to an HTML sign-in page and returns 200 OK,
        # so raise_for_status() never catches this — check the content type instead.
        raise Exception(_NOT_PUBLIC)
    response.encoding = 'utf-8'
    return response.text
