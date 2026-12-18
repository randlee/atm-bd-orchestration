# atm-bd 0.25.42 prerelease — atm-bd-orchestration dogfood (fenix, 2026-12-17)

**Verdict: PASS**

The 0.25.41 FAIL (`metadata.phase` not checked on match-selected beads) is fixed.

## Inputs

- **atm-bd wheel:** `atm_bd-0.25.42-cp311-abi3-macosx_11_0_arm64.whl`, from tag `prerelease/v0.25.42` (8ea16ab3).
  - sha256 `95d683c2a60436235f4a3ea25448542b240fd5f671b154ddbfa3cb80071d44b4`, matching ab-lead's.
- **atm-bd-orchestration:** wheel built from #1091 head `e96377c0817c703faf17e3286af467a32234723a`.
- **Real phase:** atm-core `bv`. 49 live beads, read-only via `BEADS_DIR`; nothing installed under the real HOME; settings.json md5 unchanged.
- **Phase file:** the scratch worktree's `phase-bv.toml`, with `match = ["atm-phase-{phase}*", "atm-{phase}-*"]`.

## Runs (raw)

1. **`atm-bd verify --phase bv`** (match set): rc=0 `phase bv: valid`.
   - The root is closed, so the early return applies (ruling E).
2. **Verify's own `cli._validate_bead_models`**, with `match` and the phase from the config and the root forced open:

   | Case | Result |
   |---|---|
   | Live, no `match` | PASS. "Selected 17 non-root beads"; 31 outside-prefix warnings |
   | Live, with `match` | PASS. "Selected 48 non-root beads"; 0 outside-prefix warnings |
   | `difficulty=medium` on `atm-bv-1.qa3-f1-r1-fix` | REFUSED: "Input should be 'hard', 'normal' or 'fast'" |
   | Unknown key | PASS (kept) |
   | Missing id | REFUSED: "id: Field required; provide the bead id" |
   | `metadata.phase="bw"`, open, match-selected | REFUSED: "metadata.phase must be bv; correct the bead phase" |
   | `metadata.phase="bw"`, closed, match-selected | REFUSED (same message) |

3. **`validate_phase` directly:**

   | Case | Result |
   |---|---|
   | Match id, phase `bw` | refused |
   | Match id, phase `bv` | `[]` |
   | Prefix id, phase `bw` | refused |

## Observation (non-blocking)

- On a prefix id, a phase mismatch is reported twice: the new selected-bead check, and the model's "metadata.phase must match the phase in id".
- This is cosmetic only.

## Verified / not verified

- **Verified:** the checksum, and all of the cases above on real bead data.
- **Not verified:** an open real phase end to end (`start`, hooks, cron), because atm-core has none in the current config format.
