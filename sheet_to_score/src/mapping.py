"""Increment 5: Translate parsed Break notes into a full ABC notation string.

Each instrument gets a fixed staff-line position (percussion staff, one
shared 5-line staff for all instruments — top-to-bottom order below) and
each note character is bucketed into one of 7 notehead "roles": accent
(the plain/default filled notehead — no override needed), ghost, open,
muted, rim, buzz, slap. The role tables here start from
sheets_to_banana/src/mapping.py's per-instrument note-char tables
(_AGOGO, _CHOCALHO, _REPIQUE, _CAIXA, _TIMBAU, _HIGH_SURDO/_LOW_SURDO/_MID_SURDO),
re-bucketed by musical role instead of BananaDrum style index — see
.claude/.skills/understand-sapu-music-notes for what each character means.

abcm2ps has no built-in keyword notehead styles (confirmed empirically in
Increment 1 — see doc/plan.md): every non-default notehead needs a hand-drawn
PostScript procedure registered via %%beginps/%%endps, referenced from a
per-voice %%map as an alias pitch (heads=<procname> print=<real staff pitch>).
Validated multi-voice recipe (see doc/plan.md Increment 1 addendum): the
%%map/%%voicemap pair for a voice must appear in the tune BODY, right after
a bare "V:n" switch line — declaring them in the V: header line or via
inline "[V:n]" body markers silently drops the map.

Polyrhythm (6/8) groups are out of scope for v1: parse.py already replaces
their span with rests in Break.tracks, so no note-level handling is needed
here — this module only logs one warning per skipped group.

abcm2ps also has a hard "Too many voices per staff" limit once per-voice
%%map/%%voicemap are involved — empirically 4 voices max per staff group
(5+ aborts the whole render; confirmed with and without maps, see
doc/plan.md). With up to 9 instruments, voices are chunked into multiple
%%score staff groups of at most 4 — still "barlines joined" across the
whole system, since every staff in one %%score system shares barlines
regardless of how many groups it's split into.
"""

import logging
from .parse import Break

logger = logging.getLogger(__name__)

# ── staff layout (top-to-bottom) ────────────────────────────────────────────

INSTRUMENT_ORDER = [
    'agogo', 'chocalho', 'tamborim', 'repique', 'caixa',
    'timbau', 'high_surdo', 'mid_surdo', 'low_surdo',
]

# abcm2ps aborts the whole render with "Too many voices per staff" beyond
# this many voices sharing one %%score group when maps are involved.
_MAX_VOICES_PER_STAFF = 4

_LABEL = {
    'agogo': 'Agogô', 'chocalho': 'Chocalho', 'tamborim': 'Tamborim',
    'repique': 'Repique', 'caixa': 'Caixa', 'timbau': 'Timbau',
    'high_surdo': 'High Surdo', 'mid_surdo': 'Mid Surdo', 'low_surdo': 'Low Surdo',
}

# One shared 5-line staff: f (top line) down to E (bottom line), 9 consecutive
# diatonic positions — no ledger lines needed. First-draft, to be tuned once a
# real render is seen (per doc/plan.md).
_PITCH = {
    'agogo': 'f', 'chocalho': 'e', 'tamborim': 'd', 'repique': 'c',
    'caixa': 'B', 'timbau': 'A', 'high_surdo': 'G', 'mid_surdo': 'F', 'low_surdo': 'E',
}

# ── note character → notehead role, per instrument ──────────────────────────
# 'accent' needs no map entry (it's abcm2ps's default filled notehead).

_ROLE_TABLES: dict[str, dict[str, str]] = {
    'agogo':      {'L': 'open', 'H': 'accent'},
    'chocalho':   {'X': 'accent', 'x': 'ghost'},
    'tamborim':   {'X': 'accent', 'x': 'ghost'},
    # 'K' has no documented meaning in understand-sapu-music-notes but sheets_to_banana
    # gives it its own BananaDrum style, distinct from X/x/O/S/W/'/' — bucketed as a rim
    # variant here as a first guess; tune once its actual meaning is confirmed.
    'repique':    {'X': 'accent', 'x': 'ghost', '/': 'rim', 'K': 'rim', 'W': 'buzz', 'O': 'open', 'S': 'slap'},
    'caixa':      {'X': 'accent', 'x': 'ghost', 'W': 'buzz', '/': 'rim'},
    'timbau':     {'S': 'slap', 'O': 'open'},          # 'OO' (two 1/32nd tones) unmapped -> rest, matches sibling
    'high_surdo': {'X': 'accent', 'D': 'muted'},       # 'W' (roll) unmapped -> rest, matches sibling
    'low_surdo':  {'1': 'accent', 'O': 'accent', 'D': 'muted'},
    'mid_surdo':  {'2': 'accent', 'O': 'accent', 'D': 'muted'},
}

# Alias pitch used in the ABC body to trigger each non-default role via %%map;
# always paired with print=<instrument's real staff pitch> so it's drawn in
# the right place regardless of which alias triggered it.
_ROLE_ALIAS = {
    'ghost': '^c', 'open': '_c', 'muted': '=c',
    'rim': "^c'", 'buzz': "_c'", 'slap': "=c'",
}

# Custom notehead shapes (abcm2ps has no built-ins — see module docstring).
# x y already on the PostScript stack when the proc is called; M = moveto.
_HEAD_PROCS = {
    'ghost': "M currentpoint 1.3 0 360 arc fill",
    'open':  "M currentpoint 3.0 0 360 arc stroke",
    'muted': "M -2.5 0 RM 2.5 2.5 RL 2.5 -2.5 RL -2.5 -2.5 RL -2.5 2.5 RL fill",
    'rim':   "1.2 SLW M -2.5 -2.5 RM 5 5 RL -5 0 RM 5 -5 RL stroke",
    'buzz':  "1.0 SLW M -3 -2 RM 2 4 RL 2 -4 RM 2 4 RL stroke",
    # Validated in Increment 1's spike (doc/plan.md).
    'slap':  "1.2 SLW M -2.4 4.8 RM 2.4 8.0 RL 2.4 -7.4 RL -1.0 0.0 RL -1.8 6.4 RL stroke",
}


def _classify(name: str) -> str | None:
    """Return an internal instrument kind string, or None if unrecognised."""
    n = name.lower()
    if 'surdo' in n:
        # 'Surdo Mor' or 'Surdo 3a' → High Surdo; everything else → split
        if 'mor' in n or '3' in n:
            return 'high_surdo'
        return 'surdo_split'
    if 'caixa'    in n: return 'caixa'
    if 'repique'  in n or 'repinique' in n: return 'repique'
    if 'timbau'   in n: return 'timbau'
    if 'tamborim' in n: return 'tamborim'
    if 'chocalho' in n: return 'chocalho'
    if 'agog'     in n: return 'agogo'   # matches 'agogô' and 'agogo'
    return None


def _resolve_voices(brk: Break) -> list[tuple[str, list[str]]]:
    """Return (instrument_kind, notes) pairs present in `brk`, in staff order.

    The Surdo 1a/2a row yields two voices (low_surdo, mid_surdo) sharing the
    same raw note list — each role table only recognises its own characters,
    so the other surdo's notes naturally fall through to rests.
    """
    by_kind: dict[str, list[str]] = {}
    for name, notes in brk.tracks.items():
        kind = _classify(name)
        if kind is None:
            logger.error("Unexpected instrument '%s' — no ABC mapping, skipped", name)
            continue
        if kind == 'surdo_split':
            by_kind['low_surdo'] = notes
            by_kind['mid_surdo'] = notes
        else:
            by_kind[kind] = notes
    return [(k, by_kind[k]) for k in INSTRUMENT_ORDER if k in by_kind]


def _notes_to_abc(kind: str, notes: list[str]) -> str:
    """Translate one instrument's raw note characters into an ABC note line."""
    pitch = _PITCH[kind]
    roles = _ROLE_TABLES[kind]
    symbols = []
    for n in notes:
        role = roles.get(n)
        if role is None:
            symbols.append('z')
        elif role == 'accent':
            symbols.append(pitch)
        else:
            symbols.append(_ROLE_ALIAS[role])
    bars = [' '.join(symbols[i:i + 16]) for i in range(0, len(symbols), 16)]
    return ' | '.join(bars) + ' |]'


def _warn_skipped_polygroups(brk: Break) -> None:
    for name, groups in brk.polygroups.items():
        for pg in groups:
            logger.warning(
                "Polyrhythm (6/8) group on '%s' (steps %d-%d) is not yet supported "
                "and will render as rests.",
                name, pg.start, pg.end,
            )


def _head_procs_block() -> str:
    lines = ['%%beginps nosvg']
    for role, body in _HEAD_PROCS.items():
        lines.append(f'/{role}{{{body}}}!')
    lines.append('%%endps')
    return '\n'.join(lines)


def map_break_to_abc(breaks: list[Break]) -> str:
    """Build the full ABC tune-file text for every break in a sheet.

    One X: tune per break, sharing one staff (%%score groups every present
    instrument's voice) with barlines joined, M:4/4, L:1/16, no Q: tempo,
    clef=perc. Voices absent from a break are simply not emitted for it.
    """
    parts = [_head_procs_block()]

    tune_index = 0
    for brk in breaks:
        voices = _resolve_voices(brk)
        if not voices:
            continue
        tune_index += 1
        _warn_skipped_polygroups(brk)

        voice_ids = list(range(1, len(voices) + 1))
        staff_groups = [
            voice_ids[i:i + _MAX_VOICES_PER_STAFF]
            for i in range(0, len(voice_ids), _MAX_VOICES_PER_STAFF)
        ]
        score = ' '.join(f'({" ".join(str(v) for v in group)})' for group in staff_groups)
        lines = [
            f'X:{tune_index}',
            f'T:{brk.title or "Untitled"}',
            'M:4/4',
            'L:1/16',
            f'%%score {score}',
        ]
        for vid, (kind, _notes) in zip(voice_ids, voices):
            lines.append(f'V:{vid} clef=perc name="{_LABEL[kind]}"')
        lines.append('K:C')

        for vid, (kind, notes) in zip(voice_ids, voices):
            roles_used = sorted({
                role for n in notes
                if (role := _ROLE_TABLES[kind].get(n)) not in (None, 'accent')
            })
            lines.append(f'V:{vid}')
            if roles_used:
                map_name = f'map{vid}'
                for role in roles_used:
                    lines.append(f'%%map {map_name} {_ROLE_ALIAS[role]} heads={role} print={_PITCH[kind]}')
                lines.append(f'%%voicemap {map_name}')
            lines.append(_notes_to_abc(kind, notes))

        parts.append('\n'.join(lines))

    return '\n\n'.join(parts) + '\n'
