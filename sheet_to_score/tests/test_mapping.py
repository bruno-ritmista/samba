"""Tests for mapping.py — Increment 5."""

import pytest
from sheet_to_score.parse import Break, PolyGroup
from sheet_to_score.mapping import (
    _classify, _resolve_voices, _notes_to_abc, map_break_to_abc,
    INSTRUMENT_ORDER, _PITCH, _HEAD_PROCS,
)


# ── _classify ────────────────────────────────────────────────────────────────

def test_classify_surdo_split():
    assert _classify('Surdo 1a/"2a"') == 'surdo_split'


def test_classify_high_surdo_by_number():
    assert _classify('Surdo 3a') == 'high_surdo'


def test_classify_high_surdo_by_mor():
    assert _classify('Surdo Mor') == 'high_surdo'


def test_classify_caixa():
    assert _classify('Caixa') == 'caixa'


def test_classify_repique_and_repinique():
    assert _classify('Repique') == 'repique'
    assert _classify('Repinique') == 'repique'


def test_classify_agogo_with_circumflex():
    assert _classify('Agogô') == 'agogo'


def test_classify_unknown_returns_none():
    assert _classify('Kazoo') is None


# ── _resolve_voices ────────────────────────────────────────────────────────

def test_resolve_voices_single_instrument():
    brk = Break(title='B', tracks={'Caixa': ['X'] * 16})
    voices = _resolve_voices(brk)
    assert voices == [('caixa', ['X'] * 16)]


def test_resolve_voices_surdo_split_yields_two_voices():
    brk = Break(title='B', tracks={'Surdo 1a/"2a"': ['1', '2', 'O', '0']})
    voices = _resolve_voices(brk)
    kinds = [k for k, _ in voices]
    assert kinds == ['mid_surdo', 'low_surdo']  # staff order: mid above low (INSTRUMENT_ORDER)
    for k, notes in voices:
        assert notes == ['1', '2', 'O', '0']  # both voices see the same raw notes


def test_resolve_voices_follows_staff_order_regardless_of_dict_order():
    brk = Break(title='B', tracks={'Caixa': ['X'], 'Agogô': ['L']})
    voices = _resolve_voices(brk)
    assert [k for k, _ in voices] == ['agogo', 'caixa']  # agogo is earlier in INSTRUMENT_ORDER


def test_resolve_voices_skips_unknown_instrument():
    brk = Break(title='B', tracks={'Caixa': ['X'], 'Kazoo': ['X']})
    voices = _resolve_voices(brk)
    assert [k for k, _ in voices] == ['caixa']


# ── _notes_to_abc ──────────────────────────────────────────────────────────

def test_notes_to_abc_accent_uses_plain_pitch():
    result = _notes_to_abc('caixa', ['X'] * 16)
    assert result.count('B') == 16
    assert '^' not in result


def test_notes_to_abc_rest_becomes_z():
    result = _notes_to_abc('caixa', ['0'] * 16)
    assert result.count('z') == 16


def test_notes_to_abc_ghost_uses_role_alias():
    result = _notes_to_abc('caixa', ['x'] + ['0'] * 15)
    assert '^c' in result


def test_notes_to_abc_unmapped_char_becomes_rest():
    # 'S' has no entry in the caixa role table
    result = _notes_to_abc('caixa', ['S'] + ['0'] * 15)
    assert result.split('|')[0].strip().split()[0] == 'z'


def test_notes_to_abc_inserts_barline_every_16_steps():
    result = _notes_to_abc('caixa', ['X'] * 32)
    assert result.count('|') == 2  # one mid-bar '|' + final '|]'
    assert result.endswith('|]')


# ── map_break_to_abc ───────────────────────────────────────────────────────

def test_map_break_to_abc_includes_head_procs_once():
    brk = Break(title='B', tracks={'Caixa': ['X'] * 16})
    abc = map_break_to_abc([brk])
    assert abc.count('%%beginps') == 1
    for role in _HEAD_PROCS:
        assert f'/{role}{{' in abc


def test_map_break_to_abc_tune_header_fields():
    brk = Break(title='My Break', tracks={'Caixa': ['X'] * 16})
    abc = map_break_to_abc([brk])
    assert 'X:1' in abc
    assert 'T:My Break' in abc
    assert 'M:4/4' in abc
    assert 'L:1/16' in abc
    assert 'K:C' in abc
    assert 'Q:' not in abc  # no tempo field, per the design plan
    assert 'clef=perc' in abc


def test_map_break_to_abc_untitled_break():
    brk = Break(title='', tracks={'Caixa': ['X'] * 16})
    abc = map_break_to_abc([brk])
    assert 'T:Untitled' in abc


def test_map_break_to_abc_multiple_breaks_increment_x_index():
    breaks = [
        Break(title='A', tracks={'Caixa': ['X'] * 16}),
        Break(title='B', tracks={'Caixa': ['X'] * 16}),
    ]
    abc = map_break_to_abc(breaks)
    assert 'X:1' in abc
    assert 'X:2' in abc


def test_map_break_to_abc_skips_break_with_no_recognised_instruments():
    breaks = [
        Break(title='Unknown only', tracks={'Kazoo': ['X'] * 16}),
        Break(title='Known', tracks={'Caixa': ['X'] * 16}),
    ]
    abc = map_break_to_abc(breaks)
    # Only one tune should be emitted, indexed X:1 (not X:2)
    assert abc.count('X:') == 1
    assert 'X:1' in abc
    assert 'T:Known' in abc


def test_map_break_to_abc_polygroup_logs_warning(caplog):
    import logging
    brk = Break(
        title='B',
        tracks={'Repique': ['0'] * 16},
        polygroups={'Repique': [PolyGroup(start=0, end=3, notes=['X', 'X', 'X'])]},
    )
    with caplog.at_level(logging.WARNING):
        map_break_to_abc([brk])
    assert 'polyrhythm' in caplog.text.lower()


def test_map_break_to_abc_score_lists_all_present_voices():
    brk = Break(title='B', tracks={'Caixa': ['X'] * 16, 'Agogô': ['L'] * 16})
    abc = map_break_to_abc([brk])
    assert '%%score (1 2)' in abc
