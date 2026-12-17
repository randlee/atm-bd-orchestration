# atm-bd 0.25.41 prerelease — atm-bd-orchestration dogfood (fenix, 2026-12-17)

**Verdict: FAIL (one contract check)**

`match` works. A present `metadata.phase` is not checked on match-selected beads, against signed §1 ("a value that is present must match").

## Inputs

- **atm-bd wheel:** `atm_bd-0.25.41-cp311-abi3-macosx_11_0_arm64.whl`, from tag `prerelease/v0.25.41` (7e489958).
  - sha256 `97d5d76529f659ea726d3224ecae5514bb55e8a36537ccd851929f7bf5fa7b5e`, matching ab-lead's.
- **atm-bd-orchestration:** wheel built from #1091 head `e96377c0817c703faf17e3286af467a32234723a`.
- **Real phase:** atm-core `bv`. 49 live beads, read-only via `BEADS_DIR`; nothing installed under the real HOME; settings.json md5 unchanged.
- **Phase file:** the scratch worktree's `phase-bv.toml`, with `match = ["atm-phase-{phase}*", "atm-{phase}-*"]`.

## Runs (raw)

1. **`atm-bd verify --phase bv`:** rc=0 `phase bv: valid`, both without and with `match`.
   - The root is closed, so the early return applies (ruling E).
2. **Verify's own `cli._validate_bead_models`**, with `match` and the phase from the config and the root forced open:

   | Case | Result |
   |---|---|
   | Live, no `match` | PASS. "Selected 17 non-root beads"; 31 outside-prefix warnings (same as 0.25.40) |
   | Live, with `match` | PASS. "Selected 48 non-root beads"; 0 outside-prefix warnings. `match` selects all 48 non-root beads |
   | Planted `difficulty=medium` on `atm-bv-1.qa3-f1-r1-fix` | REFUSED: "Input should be 'hard', 'normal' or 'fast'" |
   | Planted unknown key | PASS (kept) |
   | Planted missing id | REFUSED: "id: Field required; provide the bead id" |
   | **Planted `metadata.phase="bw"` on `atm-bv-1.qa3-f1-r1-fix`** | **PASS. Should be refused** |

3. **`models.beads.validate_phase` directly**, with `phase="bv"` and `match=["atm-{phase}-*"]`:

   | Case | Result |
   |---|---|
   | id `atm-phase-bv.x`, `metadata.phase="bw"` | refused: "metadata.phase must match the phase in id" |
   | id `atm-bv-1.x`, `metadata.phase="bw"` | `[]` (not checked) |

## Finding

**`metadata.phase` is not checked on match-selected beads.**

- **Cause:** `Bead.phase_matches_id` (`models/beads.py:89-99`) takes the phase only from `-phase-<x>` in the id. A bead selected by a `match` glob has no `-phase-` in its id, so a wrong `metadata.phase` passes.
- **Fix:** in `validate_phase`, for every selected bead, if `metadata.phase` is present it must equal the phase being verified.
- **Impact today:** none on real data. 47 of bv's 49 beads carry `metadata.phase="bv"` and 2 carry none.
- **Why it still matters:** the selection path that `match` adds is exactly the one that skips the signed check.

## Verified / not verified

- **Verified:** the checksum; `match` selection (48/48); value set; unknown key; missing id; the phase mismatch on both paths.
- **Not verified:** an open real phase end to end (`start`, hooks, cron), because atm-core has none in the current config format.
