# atm-bd 0.25.46 prerelease — atm-bd-orchestration dogfood (fenix, 2026-12-18)

**Verdict: FAIL.**

The installed test_validate_plan schema test still fails, on 7 schemas instead of 6. Install, verify and the schema checks PASS.

## Inputs

- **atm-bd wheel:** `atm_bd-0.25.46-cp311-abi3-macosx_11_0_arm64.whl`, from tag `prerelease/v0.25.46` (5592a8c2).
  - sha256 `8fcd1e9844ee10597af537db47de00a64fec2110e2d1e55bf5066e01503b3bd4`.
- **atm-bd-orchestration:** #1095 head `b77ecdd9`, now merged to develop as `013afe8a`, plus #1094's `TIMEOUT_MS = 2500` for the verify run.
- **Clean tree:** a fresh detached atm-core `origin/develop` worktree, the current-format `phase-bv.toml`, temp HOME, `BEADS_DIR`.
  - The real-HOME `settings.json` is unchanged; `atm hook list --phase bv` shows `none`.
  - No `start` was run, and nothing was installed under the real HOME.

## Results

1. **install:** rc=0 (the known prefix-lookup message).
2. **`verify --phase bv`:** rc=0 `phase bv: valid`.
3. **Schema validator:**

   | Case | Result |
   |---|---|
   | Live | PASS |
   | `medium` | REFUSED |
   | Unknown key | PASS (kept) |
   | Missing id | REFUSED |
   | `phase=bw` | REFUSED |

4. **Package tests**, in the #1095 worktree on 0.25.46: 2 failed, 1651 passed.
   - **a) `test_skill_suites` (the installed suite): 8 failed.**
     - 7 are `ValidatePlan.test_published_schemas_are_exported_from_the_models`, for finding, fix, gate, qa, root, sprint and stack. dev-bead now passes; finding and root are newly failing.
     - The kit schemas from #492 still differ from orchestration's `bead_schema.py export` in 114–145 places each. Each schema's first diff: `$defs/Dependency/properties/depends_on_id` is `string|null` (default null) in the kit, but a required `string` in orchestration's export.
     - So the regenerated kit is atm-bd's base models, and orchestration's export is its own profile models. The test asserts they are identical, and they are no longer meant to be.
     - **This needs a ruling on the contract:** either orchestration's test drops the kit comparison and keeps only its own shipped schemas, or the kit must match the profile export.
   - **b) `test_script_runtime::test_empty_uv_cache_failure_names_warm_recipe`:** failed in the full run and passes alone. It is order- or load-dependent, so it is a flaky existing test that needs a deterministic redesign. It is not an atm-bd issue.

## Rerun after ruling (3): PASS

- **Package:** #1098 head 71d0ff946865da8490fcdf5838107efc46d35995 (the test-only schema-test fix) merged with #1094 head 1b22a3cbb624e8bec10be08d30ac0bbc110b9836 (`TIMEOUT_MS`).
  - The scratch merge is never pushed.
  - Same 0.25.46 wheel and same clean atm-core tree.
- **Results:**
  - install rc=0.
  - `verify --phase bv` rc=0 `phase bv: valid`.
  - The real-HOME settings.json is unchanged; `atm hook list --phase bv` shows `none`.
- **Full package tests:** 1 failed, 1653 passed.
  - `test_skill_suites`, the installed suite including `test_validate_plan`, PASSES.
  - The single failure is `test_script_runtime::test_empty_uv_cache_failure_names_warm_recipe`, the order/load-dependent flaky test filed as #1096. It passes alone and is unrelated to atm-bd.
- The model-containment work is filed as #1097 (next orchestration phase).
- **Verdict:** 0.25.46 PASSES for orchestration with #1094 and #1098. The #1096 flake is orchestration's own and is tracked.
