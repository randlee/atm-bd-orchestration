# atm-bd-orchestration

atm-bd-orchestration is an extension of
[atm-bd-lite](https://github.com/randlee/atm-bd/blob/main/plugins/atm-bd-lite/README.md)
and follows the same planning and sprint layout. Both are profiles for the
[atm-bd](https://pypi.org/project/atm-bd/) orchestration framework: ATM carries
the messages and tasks, and beads (`bd`) holds the work graph.

Website: https://randlee.github.io/atm-bd-orchestration/ · Source: https://github.com/randlee/atm-bd-orchestration

## What it adds to atm-bd-lite

1. **A sanity agent.** `dev-sanity` checks each delivered piece of work with a
   TypeSafe Jev model, which verifies that the work is complete. QA review is
   gated on a passing sanity check.
2. **An optional parallax agent.** `parallax` orchestrates large waves of
   parallel work for the lead.
3. **The console.** `atm-bd console --phase <x>` is a live view of the phase.
   atm-bd-orchestration is the only profile with a working console today.

Everything else, including planning, the sprint layout, roles, QA and stack
landing, works as in atm-bd-lite. See the
[atm-bd-lite README](https://github.com/randlee/atm-bd/blob/main/plugins/atm-bd-lite/README.md).

## Quick start

```sh
uv tool install atm-bd --with atm-bd-orchestration
atm-bd install atm-bd-orchestration          # from the repository root
atm-bd start --phase <x>
atm-bd console --phase <x>                   # q quits
```

`atm-bd install` copies the profile's skills and agents into the repository and
writes `.atm-bd/atm-bd-orchestration/config.yaml` when the repository has none.

## The sanity agent

After a dev bead closes, `dev-sanity` checks each numbered deliverable at the
exact commit. It runs two subagents, `sc-sanity-jev` (TypeSafe Jev) and
`sc-sanity-llm`, and closes the sanity bead with PASS or FAIL. QA and the next
dependent sprint wait on that PASS. Jev needs `TYPESAFE_API_KEY` in the agent's
environment.

## The parallax agent

`parallax` is an optional teammate. It runs the lead's routine orchestration
of a large wave, such as dispatching ready beads and following task closes, and
sends the lead only summaries and escalations. The lead keeps rulings and
monitoring.

## The console

`atm-bd console --phase <x>` shows the phase's sprints, agents, sanity, quality
and diagnostics from the live `bd ready -l phase-<x>` query. `atm-bd cron
--phase <x>` runs one tick of the same loop without the screen, for a
scheduler.

## Related

- [atm-bd](https://pypi.org/project/atm-bd/): the orchestration framework.
- [atm-bd-lite](https://github.com/randlee/atm-bd/blob/main/plugins/atm-bd-lite/README.md): the profile this one extends.
- [Changelog](https://github.com/randlee/atm-bd-orchestration/blob/develop/plugins/atm-bd-orchestration/CHANGELOG.md).

## License

MIT
