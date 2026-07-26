# Issue #28 — Add keyword `dobra` to Surdo 3

## Context

`sheets_to_banana` expands shorthand keyword cells in a Google Sheet into note
sequences ([keywords.py](../../../git/samba/main/sheets_to_banana/src/keywords.py)).
`Levada` and `Virada` are fixed table lookups; `Corte` (issue #6) and `Subida`
(issue #14) are run-length shorthands with look-ahead.

`Dobra` is not known to the tool. Today a `Dobra` cell on a Surdo 3 row falls
through to the `pattern is None` branch, logs *"Note 'Dobra' for instrument
'Surdo 3' is not supported by the conversion tool. It will be skipped."*, and
emits 4 rests — so the beat silently disappears from the BananaDrum link.

Expected: `Dobra` on Surdo 3 always renders `.X.X` — a plain hit on the 2nd and
4th sixteenth of its beat. It is always exactly 4 columns wide (one beat), and
its shape never depends on neighbouring cells, unlike `Corte`/`Subida`.

**Verified before planning.** Injecting the table entry into a live pipeline run
against the issue's example sheet reproduced the issue's expected High Surdo
track segment `71FtV7UtDRpwB` exactly, byte for byte.

### Decisions already made with the user

| Question | Decision |
|---|---|
| Run-length behaviour | None. Always `.X.X`, no look-ahead. Plain `_KEYWORD_TABLE` entry. |
| Instruments | Surdo 3 (`high_surdo`) only. Other rows keep the existing "not supported" warning + rests. |
| Note style | Plain `X` on both hits (BananaDrum style `1`), **not** the damped `D`. |
| Share `_CORTE_END`? | **No.** `_CORTE_END` happens to be the same 4 steps, but that is coincidence, not shared meaning. Independent literal. |
| Docs | Update the domain skill file, and backfill the undocumented `Corte`/`Subida` while there. |
| Delivery | Branch + PR closing #28. |

---

## Prerequisite (user action, blocks the e2e test step)

The e2e test reads live sheet tab **gid=1185929018**
(`1iksYNiaMQMnQzk6Qsji2RlzqjvoIB_IPf7YyFBqQQYw`). That tab currently has **no
Dobra break** and matches the frozen `EXPECTED_URLS` exactly (confirmed by
running the pipeline against it).

Bruno adds a third break to that tab — 4 rows, appended after the `Surdo 3`
corte row, mirroring the Dobra break already present on the other tab:

| Row | Col 0 | Notes |
|---|---|---|
| 1 | *(empty)* | separator row |
| 2 | `Dobra` | break header |
| 3 | `1 - 4` | section label |
| 4 | `Surdo 3` | `Dobra` in cols 1, 9, 13 (beats 1, 3, 4) |

Beat 2 is deliberately left empty and beats 3–4 are consecutive — this proves in
one row that dobra is *not* run-length sensitive.

> If the sheet has not been updated when implementation starts, do everything
> else and leave the `test_e2e.py` step for last — do not guess at the sheet
> content.

---

## Implementation

### 1. `sheets_to_banana/src/keywords.py` — the actual fix

One entry appended to `_KEYWORD_TABLE` (after the `virada` block, ~line 26):

```python
    ('dobra', 'high_surdo'):    '0 X 0 X'.split(),
```

That is the whole behaviour change. It needs no new function and no change to
`expand_keywords`:

- `_is_keyword('Dobra')` is already `True` — `b` and `r` are not in
  `_NOTE_CHARS_RE`, so it is not mistaken for a note cell.
- Lookup is already `cell.lower()`, so `DOBRA`/`Dobra`/`dobra` all work.
- `span = min(span, 4)` already clamps a merged cell to one beat.
- `offset = i % len(pattern)` is always `0` for a beat-aligned 4-step pattern,
  so the tiling logic emits `0 X 0 X` verbatim at every beat position.

Add a short comment noting that dobra is a fixed 4-column pattern with no
look-ahead — this is the thing a future reader will wonder about, given the two
neighbouring keywords that *do* look ahead.

### 2. `sheets_to_banana/tests/test_keywords.py` — unit tests

Append a new section mirroring the existing `Corte` and `Subida` sections
(same header-comment style, same `_corte_beat`-style helper or reuse it):

- `test_dobra_pattern` — single `Dobra` on beat 1 → `0 X 0 X`.
- `test_dobra_consecutive_unchanged` — four consecutive `Dobra` beats → every
  one of them `0 X 0 X`. **This is the test that matters**: it is what
  distinguishes dobra from corte and would catch someone later "helpfully"
  adding look-ahead.
- `test_dobra_case_insensitive` — `DOBRA` / `Dobra` / `dobra` identical.
- `test_dobra_unsupported_for_other_instruments` — `Dobra` on `Caixa` → 4 rests.

### 3. `sheets_to_banana/tests/test_parse.py` — end-to-end through the pipeline

Append after the Subida section (~line 663), following
`test_short_corte_full_pattern`'s shape (`make_csv` → `parse_sheet` →
`map_break` → assert notes → `encode_url` → assert segment):

```python
# ── 'Dobra' keyword on Surdo 3 (issue #28) end-to-end ────────────────────────

def test_dobra_full_pattern():
    """Dobra on beats 1, 3, 4 of bar 1 → '.X.X' on each, regardless of the gap."""
    notes = (['Dobra'] + [''] * 3) + [''] * 4 + (['Dobra'] + [''] * 3) * 2 + [''] * 48
    ...
    assert high_surdo[0].notes == ['0','1','0','1', '0','0','0','0',
                                   '0','1','0','1', '0','1','0','1']
    assert '.7khGu' in encode_url(tracks)
```

`7khGu` is verified — it is the segment the real pipeline produces for exactly
these 16 steps.

### 4. `sheets_to_banana/tests/test_e2e.py` — live-sheet coverage

Mirror the sheet rows added in the prerequisite:

```python
    dobra_beat = ['Dobra'] + [''] * 3
```

and append to `canonical_csv()`'s `make_csv(...)`:

```python
        empty_row(),
        break_header('Dobra'),
        section_label('1 - 4'),
        instrument_row('Surdo 3', dobra_beat + [''] * 4 + dobra_beat * 2 + [''] * 48),
```

Add one entry to `EXPECTED_URLS`, leaving the existing two byte-identical:

```python
    'https://bananadrum.net/?t=Dobra&a2=4-4.120.1.1-4.16.7khGu',
```

Also update the module docstring's keyword list (`levada/virada/corte` → add
`dobra`) in `canonical_csv`'s docstring.

> All three URLs above were produced by running the real CLI against the
> reconstructed canonical CSV, so they are not guesses. But **re-verify the new
> one opens correctly in bananadrum.net** before freezing it — that is the whole
> point of this test file.

### 5. `.claude/.skills/understand-sapu-music-notes/SKILL.md` — docs

The "Keyword values" section (~line 121) documents only `Levada` and `Virada`;
`Corte` and `Subida` were never written up. Rename the section to cover all of
them and extend the table:

| Keyword | Instrument | Meaning |
|---|---|---|
| `Levada` | all | standard groove for the merged span |
| `Virada` | all | standard fill/transition for the merged span |
| `Corte` | Surdo 3a | run-length cut: mid beats `..X.`, final beat `.X.X` |
| `Subida` | Repique | run-length build-up: lead `X./.`, penultimate `X.//`, last `.W.O` |
| `Dobra` | Surdo 3a | always `.X.X`, one beat, independent of neighbours |

Line 146 of that file calls a plain `X` "the corte/cut" — now misleading next to
a real `Corte` keyword. Reword it.

Nothing to change in `README.md` or `FAQ.md` — neither lists keywords.

> Out of repo, Bruno's call: the template sheet's own README tab
> (`1NL_UpLsLf1YSnPphxxP7Mdu-IdTzckSYDjZsCih0LCw`) is what end users read. It
> should learn about `Dobra` too, but that is a manual edit.

---

## Delivery

1. Invoke the `start-feature` skill first and let it create the branch/worktree.
   *(Note: `.bare/.personal-claude/.skills/start-feature/` was empty when this
   plan was written — the skill directory exists but has no `SKILL.md`. If it is
   still unavailable, fall back to step 2.)*
2. Fallback, matching the `subida-repinique` setup:
   ```bash
   git worktree add ../dobra-surdo3 -b feature/add-keyword-dobra-for-surdo3 main
   ```
   Branch name follows `feature/add-keyword-subida-for-repinique`.
3. Commit, push, open a PR with `Closes #28` in the body.

---

## Verification

```bash
cd sheets_to_banana
pip install -r doc/requirements-dev.txt
pytest tests/ -v
```

- All existing tests must still pass — especially `test_short_corte_full_pattern`
  and `test_long_corte_full_pattern`, which assert the `.X.X` shape that dobra
  now duplicates.
- `test_e2e.py` must actually **run, not skip**. It `pytest.skip`s when Google
  Sheets is unreachable, which would hide a stale `EXPECTED_URLS`. Confirm it
  reports as passed, not skipped.

Then confirm against the issue's own example, which is the real acceptance test:

```bash
python sheets_to_banana \
  "https://docs.google.com/spreadsheets/d/1sbN_NpymD0QIyyBUDaHqPvygHtHJKfs7T_4PKT0K8zQ/edit" \
  --tempo 110
```

The High Surdo segment of the printed URL must be **`71FtV7UtDRpwB`**, matching
the link in issue #28. Track ordering and the `?t=` title will differ from the
issue's link (that one was hand-built in BananaDrum) — only the `7…` segment is
the assertion. No "not supported… will be skipped" warning may appear on stderr.

Finally, open the printed URL in bananadrum.net and confirm the Surdo 3 row
sounds/looks like the issue's reference link.
