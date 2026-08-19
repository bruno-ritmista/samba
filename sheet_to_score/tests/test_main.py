"""Tests for __main__.py — Increment 7.

fetch_csv (network) and render_pdf (external abcm2ps/Ghostscript binaries,
not available in the pytest CI job — see tests/test_render.py) are mocked;
the real pipeline was validated empirically (see doc/plan.md).
"""

import re
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from sheet_to_score.__main__ import _default_output_path, main


def test_default_output_path_from_title():
    assert Path(_default_output_path('Levada Após')).name == 'Levada_Após.pdf'


def test_default_output_path_falls_back_when_title_empty():
    name = Path(_default_output_path('')).name
    assert re.fullmatch(r'sheet_to_score_\d{8}_\d{6}\.pdf', name)


_SAMPLE_CSV = (
    'My Song\n'
    '1 - 4\n'
    'Caixa,X,,,,,,,,,,,,,,,\n'
)


def test_main_end_to_end_writes_pdf(tmp_path, monkeypatch, capsys):
    url = 'https://docs.google.com/spreadsheets/d/MYID/edit'
    out_path = tmp_path / 'out.pdf'
    monkeypatch.setattr(sys, 'argv', ['sheet_to_score', url, '-o', str(out_path)])

    with patch('sheet_to_score.__main__.fetch_csv', return_value=_SAMPLE_CSV), \
         patch('sheet_to_score.__main__.render_pdf') as mock_render:
        main()

    mock_render.assert_called_once()
    abc_arg, out_arg = mock_render.call_args.args
    assert 'X:1' in abc_arg
    assert out_arg == str(out_path)
    assert str(out_path) in capsys.readouterr().out


def test_main_exits_on_fetch_failure(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['sheet_to_score', 'https://not-a-sheet.example'])
    with patch('sheet_to_score.__main__.fetch_csv', side_effect=ValueError("bad url")):
        with pytest.raises(SystemExit) as exc:
            main()
    assert exc.value.code == 1


def test_main_exits_when_no_breaks_found(monkeypatch):
    url = 'https://docs.google.com/spreadsheets/d/MYID/edit'
    monkeypatch.setattr(sys, 'argv', ['sheet_to_score', url])
    with patch('sheet_to_score.__main__.fetch_csv', return_value=''):
        with pytest.raises(SystemExit) as exc:
            main()
    assert exc.value.code == 1
