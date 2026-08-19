"""Tests for render.py — Increment 6.

abcm2ps/Ghostscript are apt-level dependencies, not available in the pytest
CI job (test_suite.yml has no apt-get step — only sheet_to_score.ipynb's own
Mode C notebook execution installs them). All subprocess calls are mocked
here; the real pipeline was validated empirically against the actual
binaries locally (see doc/plan.md Increments 1 and 5).
"""

import subprocess
import pytest
from unittest.mock import patch, Mock

from sheet_to_score.render import render_pdf


def _mock_run(returncode=0, stderr=""):
    result = Mock()
    result.returncode = returncode
    result.stderr = stderr
    return result


def test_render_pdf_calls_abcm2ps_then_gs(tmp_path):
    out_path = tmp_path / "out.pdf"
    with patch("sheet_to_score.render.subprocess.run", return_value=_mock_run()) as mock_run:
        render_pdf("X:1\nT:Test\n", str(out_path))

    assert mock_run.call_count == 2
    abcm2ps_call, gs_call = mock_run.call_args_list
    assert abcm2ps_call.args[0][0] == "abcm2ps"
    assert gs_call.args[0][0] == "gs"
    assert f"-sOutputFile={out_path}" in gs_call.args[0]


def test_render_pdf_writes_page_directives_and_abc_to_temp_file(tmp_path):
    out_path = tmp_path / "out.pdf"
    written = {}

    def _capture_run(cmd, **kwargs):
        if cmd[0] == "abcm2ps":
            written["abc_path"] = cmd[1]
            written["content"] = open(cmd[1], encoding="utf-8").read()
        return _mock_run()

    with patch("sheet_to_score.render.subprocess.run", side_effect=_capture_run):
        render_pdf("X:1\nT:Test\n", str(out_path))

    assert "%%pagewidth" in written["content"]
    assert "X:1" in written["content"]


def test_render_pdf_raises_on_abcm2ps_failure(tmp_path):
    out_path = tmp_path / "out.pdf"
    with patch("sheet_to_score.render.subprocess.run", return_value=_mock_run(returncode=1, stderr="bad abc")):
        with pytest.raises(Exception, match="abcm2ps failed"):
            render_pdf("X:1\n", str(out_path))


def test_render_pdf_raises_on_ghostscript_failure(tmp_path):
    out_path = tmp_path / "out.pdf"
    results = [_mock_run(returncode=0), _mock_run(returncode=1, stderr="bad ps")]
    with patch("sheet_to_score.render.subprocess.run", side_effect=results):
        with pytest.raises(Exception, match="Ghostscript failed"):
            render_pdf("X:1\n", str(out_path))
