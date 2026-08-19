"""Increment 7: CLI entry point for sheet_to_score.

Usage:
    python -m sheet_to_score <sheets_url> [-o out.pdf]

No break selection (unlike sheets_to_banana): the whole sheet always renders
as one continuous document, one PDF per Sheet — see doc/plan.md "Rendering
parameters".
"""

import argparse
import logging
import re
import sys
from datetime import datetime
from pathlib import Path

from sheet_to_score.fetch import fetch_csv
from sheet_to_score.parse import parse_sheet, parse_song_title
from sheet_to_score.mapping import map_break_to_abc
from sheet_to_score.render import render_pdf

logger = logging.getLogger(__name__)

OUTPUT_DIR = Path.cwd() / 'output'


def _default_output_path(title: str) -> str:
    slug = re.sub(r'[^\w\-]+', '_', title).strip('_') if title else ''
    name = f'{slug}.pdf' if slug else f'sheet_to_score_{datetime.now():%Y%m%d_%H%M%S}.pdf'
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return str(OUTPUT_DIR / name)


def main() -> None:
    logging.basicConfig(level=logging.WARNING, format='%(levelname)-8s %(name)s: %(message)s', stream=sys.stderr)

    parser = argparse.ArgumentParser(
        prog='python -m sheet_to_score',
        description='Convert a public Google Sheet of samba percussion notes into a printed score PDF.',
    )
    parser.add_argument('url', help='Google Sheets URL (public share link)')
    parser.add_argument('-o', '--output', default=None,
                        help='Output PDF path (default: derived from the sheet title)')
    args = parser.parse_args()

    try:
        csv_text = fetch_csv(args.url)
        title = parse_song_title(csv_text)

        breaks = parse_sheet(csv_text)
        if not breaks:
            logger.error("No breaks found in sheet.")
            sys.exit(1)

        abc = map_break_to_abc(breaks)
        out_path = args.output or _default_output_path(title)
        render_pdf(abc, out_path)
    except Exception as e:
        logger.error("Failed to generate PDF: %s", e)
        sys.exit(1)

    print(out_path)


if __name__ == '__main__':
    main()
