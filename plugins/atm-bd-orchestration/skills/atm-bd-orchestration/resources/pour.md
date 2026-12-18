# Profile pour hook

Commit `.atm-bd/phase-<phase>.toml` when pouring the phase. Run `atm-bd plan-export --phase <phase>` and commit `plans/phase-<phase>/phase-<phase>.beads.jsonl`.

After the shared `/atm-beads` plan has been reviewed and imported, and its phase
root, stack bead and sprint containers exist, the phase lead attaches this
profile's execution graph. Run every command from the phase repository.

1. Preview: `.claude/skills/atm-bd-orchestration/scripts/bead-groups --validate --phase <phase>`.
   It writes nothing and reports every missing bead, missing edge and schema problem.
2. Attach: `.claude/skills/atm-bd-orchestration/scripts/bead-groups --phase <phase>`.
   Under each sprint container this pours `<sprint>.group-dev`, `<sprint>.group-sanity`
   and `<sprint>.group-qa` from `.atm-bd/atm-bd-orchestration/formulas/sprint-group.formula.toml.j2`,
   with the relations in `sprint-group.relations.json`. Each dev bead `blocks` on the
   initial sanity bead of each predecessor in the plan.
3. Check `bd show <sprint>` and `bd ready`, then run `atm-bd start --phase <phase>`.

Repour: running step 2 again creates only what is missing and never edits an
existing bead, so after sprints are added to the plan it fills in only the new
groups. A conflicting edge, a removed edge, a missing bead, or a bead at a poured
id from another formula revision refuses that sprint before anything is written.

Blocking QA findings are poured later by quality-mgr with
`bead-groups --findings <file>` (`finding-group` formula); they are not part of the
phase pour.
