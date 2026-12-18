# atm-bd 0.25.45 prerelease — atm-bd-orchestration dogfood (fenix, 2026-12-17)

**Verdict: FAIL.**

The failure is an orchestration defect that 0.25.45 correctly surfaces. It is not an atm-bd defect.

## Inputs

- **atm-bd wheel:** `atm_bd-0.25.45-cp311-abi3-macosx_11_0_arm64.whl`, from tag `prerelease/v0.25.45`.
  - sha256 `322953f541c84edeb292ebcaccb83fe3d405f78321161858b6dc2d0cf37665b5`.
  - UV_FIND_LINKS pointed at the wheel's download dir.
- **atm-bd-orchestration:** built from #1091 head `e96377c0`.
- **Clean tree:** a fresh detached worktree of atm-core `origin/develop`. Only `.atm-bd/phase-bv.toml` was replaced, with the current-format scratch copy (`phase-lead`, `match`).
- **Real phase:** bv, 49 beads, read-only via `BEADS_DIR`.
  - The real-HOME `settings.json` md5 is unchanged.
  - `atm hook list --phase bv` shows `none`.
  - No `start` was run, and nothing was installed under the real HOME.

## Results

1. **`atm-bd install atm-bd-orchestration --repo .`** (temp HOME): rc=0.
   - The known bead-prefix lookup error printed again (dolt access denied under the temp HOME). ab-lead has logged it for phase e.
2. **`atm-bd verify --phase bv`:** rc=1.
   `HOOK_CONTRACT_INVALID: scripts/task.close.py: TIMEOUT_MS: declare exactly one integer TIMEOUT_MS`.
3. **`cli._validate_bead_models`** with `match` and the root forced open:

   | Case | Result |
   |---|---|
   | Live | PASS (48 selected) |
   | `difficulty=medium` | REFUSED |
   | Unknown key | PASS (kept) |
   | Missing id | REFUSED |
   | `metadata.phase=bw` | REFUSED |

   Identical to 0.25.42–0.25.44.

## Cause of the FAIL

- Orchestration's `skills/atm-bd-orchestration/scripts/task.close.py` declares no `TIMEOUT_MS`. This is true on develop and on #1091.
- atm 1.7.2's `atm hook register` requires exactly one `TIMEOUT_MS` (`crates/atm/src/commands/hook_module.rs` `read_timeout_ms`: "expected exactly one TIMEOUT_MS assignment").
- So `atm-bd start` would already fail to register the hook on current atm. 0.25.45's verify check is correct to report it.
- It is orchestration's only hook module; there is no cron module.
- **Fix:** one line, `TIMEOUT_MS = 2500`, in `task.close.py`. 2500 is the value atm-bd's contract cites. This is orchestration's change.

## Verified / not verified

- **Verified:** the install; the verify finding and its cause in atm's own CLI source; the schema checks.
- **Not verified:** the checksum against a published value (none was given to me); `start` and the cron tick (not run, per instructions).

## Rerun with the fix: PASS

- **Fix:** atm-bd-orchestration PR #1094, head a90b30289400309fe0a505422e2bb49abf5a2c17 (`TIMEOUT_MS = 2500` in task.close.py, plus a test).
- **Run:** the same clean tree, temp HOME, 0.25.45 wheel, orchestration installed from #1094.
  - The install exited 0; the installed task.close.py has exactly one `TIMEOUT_MS = 2500`.
  - `atm-bd verify --phase bv`: rc=0 `phase bv: valid`.
  - The real-HOME settings.json md5 is unchanged, and `atm hook list --phase bv` shows `none`.
  - The schema checks are unchanged (same wheel) and pass.
- **Verdict:** 0.25.45 PASSES for orchestration once #1094 lands.
