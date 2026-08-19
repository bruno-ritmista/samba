"""Increment 6: Render an ABC string to a PDF via abcm2ps + Ghostscript.

Pipeline validated empirically in Increment 1 (see doc/plan.md):
    abcm2ps input.abc -O output.ps
    gs -dBATCH -dNOPAUSE -sDEVICE=pdfwrite -sOutputFile=output.pdf output.ps

Both binaries are expected on PATH — apt-installed by the Colab notebook
(deployment/sheet_to_score.ipynb), not a pip dependency (sibling tools are
pure pip; this is the first apt-scoped tool in the repo, per doc/plan.md).
"""

import logging
import subprocess
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)

# Screen-optimised, continuous single-page layout (see doc/plan.md
# "Rendering parameters"): a tall custom page wide enough for one staff
# system, with a large height so multi-break sheets never trigger a page
# break — hardcoded for now, to be tuned once a real render is seen.
_PAGE_DIRECTIVES = (
    "%%pagewidth 21cm\n"
    "%%pageheight 150cm\n"
    "%%staffsep 140\n"
)


def render_pdf(abc_text: str, out_path: str) -> None:
    """Render an ABC tune-file string to a PDF at out_path.

    All intermediate files (the .abc source and the intermediate .ps) are
    written to a temp directory that's cleaned up before returning.

    Raises:
        Exception: if abcm2ps or Ghostscript fail.
    """
    with tempfile.TemporaryDirectory() as tmp:
        abc_path = Path(tmp) / "score.abc"
        ps_path = Path(tmp) / "score.ps"
        abc_path.write_text(_PAGE_DIRECTIVES + abc_text, encoding="utf-8")

        result = subprocess.run(
            ["abcm2ps", str(abc_path), "-O", str(ps_path)],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            raise Exception(f"abcm2ps failed to render the score:\n{result.stderr}")

        result = subprocess.run(
            ["gs", "-dBATCH", "-dNOPAUSE", "-sDEVICE=pdfwrite",
             f"-sOutputFile={out_path}", str(ps_path)],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            raise Exception(f"Ghostscript failed to produce the PDF:\n{result.stderr}")
