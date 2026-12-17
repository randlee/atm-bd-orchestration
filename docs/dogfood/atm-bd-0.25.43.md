# atm-bd 0.25.43 prerelease (stable candidate) — atm-bd-orchestration dogfood (fenix, 2026-12-17)

**Verdict: PASS on everything that applies to orchestration.**

`start` + cron tick is not applicable: orchestration registers no hooks or crons on atm-core (details below). It was not exercised.

## Inputs

- **atm-bd wheel:** `atm_bd-0.25.43-cp311-abi3-macosx_11_0_arm64.whl`, from tag `prerelease/v0.25.43` (ea879217).
  - sha256 `92c63bda0e6eb6559bb72f0369d754356ee83355372b1c37dd0491016018a1a6`, matching ab-lead's.
- **atm-bd-orchestration:** wheel built from #1091 head `e96377c0817c703faf17e3286af467a32234723a`.
- **Real phase:** atm-core `bv`. 49 live beads, read-only via `BEADS_DIR`.
  - The real-HOME `~/.claude/settings.json` md5 is unchanged.
  - `atm hook list --phase bv` shows `none` before and after.
- **Phase file:** the scratch worktree's `phase-bv.toml`, with `match = ["atm-phase-{phase}*", "atm-{phase}-*"]`.

## Runs (raw)

1. **`atm-bd verify --phase bv`:** rc=0 `phase bv: valid`.
   - The root is closed, so the early return applies (ruling E).
2. **Verify's own `cli._validate_bead_models`**, with `match` and the phase and the root forced open:

   | Case | Result |
   |---|---|
   | Live | PASS. 48 selected; 0 outside-prefix warnings |
   | `difficulty=medium` | REFUSED |
   | Unknown key | PASS (kept) |
   | Missing id | REFUSED |
   | `metadata.phase="bw"` on a match-selected bead | REFUSED: "metadata.phase must be bv" |

   Identical to 0.25.42.
3. **`start`** (scratch config with `phase-lead = "fenix"`, run as `ATM_IDENTITY=fenix`, real HOME):
   - rc=1 `PROFILE_ENVIRONMENT_AMBIGUOUS: expected one atm-bd-orchestration 0.20.2 environment, found 0; run atm-bd install atm-bd-orchestration 0.20.2`.
   - atm-core's install record pins 0.20.2, and no pinned env exists under the real HOME.
4. **`atm-bd install atm-bd-orchestration --repo .`** (scratch worktree, temp HOME, `BEADS_DIR`):
   - rc=0, but stderr carries "failed to open database ... Access denied for user ... Run `bd config get issue_prefix`".
   - `installed.toml` was written with no `bead_prefix`.
   - 0.25.33 refused this (rc 1, PHASE_BEADS_INVALID); 0.25.43 continues with the prefix missing.
5. **What `start` would register for orchestration on atm-core:**
   - `PhaseProfile.start()` returns 0 commands.
   - `CoreProfile.start` registers a task hook only if `.claude/skills/atm-bd-orchestration/scripts/{task.close,task.assign,task.start}.py` exists, or if the profile declares `[[routes]]`. It registers a cron only if `scripts/cron.py` exists.
   - atm-core has none of these (only `bd_cache_cron.py`), and orchestration's `profile.toml` declares no `[[routes]]`.
   - So `start` registers nothing, and there is no cron tick to observe. The router/cron changes in 0.25.43 (d.9) affect lite, not orchestration.

## Why start was not forced

- Running `start` needs the pinned 0.20.2 env under the real HOME, which means an install under the real HOME.
- Running it under a temp HOME would point the `atm` CLI at a different daemon home, against the one-daemon rule.
- Either way it would register 0 commands.

## Observations (non-blocking)

1. Install exits 0 when the bead-prefix lookup fails, and leaves `bead_prefix` out of `installed.toml`. The error is printed, but rc 0 hides it from scripts.
2. A prefix-id phase mismatch is reported twice (carried over from 0.25.42).

## Verified / not verified

- **Verified:** the checksum; the schema and verify behaviour on real beads; that start registers 0 commands for orchestration on atm-core.
- **Not verified:** hooks and cron at runtime, because no registration exists for orchestration.
