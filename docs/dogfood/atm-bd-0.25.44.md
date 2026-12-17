# atm-bd 0.25.44 prerelease (stable candidate) — atm-bd-orchestration dogfood (fenix, 2026-12-17)

**Verdict: PASS on install, verify and schema. `start` + cron tick: NOT RUN, pending a go-ahead (see below).**

## Inputs

- **atm-bd wheel:** `atm_bd-0.25.44-cp311-abi3-macosx_11_0_arm64.whl`, from tag `prerelease/v0.25.44` (0ec8e5f8).
  - sha256 `dd07d817d7e20683c3b4ee2a1c6a7306e66771727df8c386627baa3c72e6f060`, matching ab-lead's.
- **atm-bd-orchestration:** built from #1091 head `e96377c0`.
- **Real phase:** atm-core `bv`, read-only via `BEADS_DIR`.
  - The real-HOME `settings.json` md5 is unchanged.
  - `atm hook list --phase bv` shows `none`.
- **Phase file:** the scratch worktree's `phase-bv.toml`, with `match`.

## Results

1. **`atm-bd verify --phase bv`:** rc=0 `phase bv: valid` (the root is closed: ruling E).
2. **`cli._validate_bead_models`** with `match`, the phase, and the root forced open:

   | Case | Result |
   |---|---|
   | Live | PASS |
   | `difficulty=medium` | REFUSED |
   | Unknown key | PASS (kept) |
   | Missing id | REFUSED |
   | `metadata.phase=bw` on a match-selected bead | REFUSED |

   Identical to 0.25.42 and 0.25.43.
3. **`start`:** with orchestration installed in the repo, `start` returns 1 command:
   `atm hook register task.close --module <repo>/.claude/skills/atm-bd-orchestration/scripts/task.close.py --phase bv --cwd <repo> --json`.
   - There is no `cron.py`, so no cron is registered and there is no cron tick to run.

## Correction to the 0.25.43 record

- The 0.25.43 record said `start` registers nothing for orchestration. That was measured before the orchestration install, which writes `scripts/task.close.py`.
- With the install, `start` registers one `task.close` hook. The cron statement stands.

## Not run

- `start` would register a real `task.close` hook for phase bv on the live atm-dev daemon.
- It also needs the pinned profile env under the real HOME, which means an install under the real HOME.
- Both are held until arch-ai or ab-lead says to go ahead.
