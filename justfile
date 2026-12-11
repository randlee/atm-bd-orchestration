lint:
    cd plugins/atm-bd-orchestration && uv run --frozen ruff check atm_bd_console tests/console
    uv run --frozen --project plugins/atm-bd-orchestration pyright

# Provision the PEP 723 Python 3.11 script environment used by the offline runtime test.
warm-py311:
    uv run --python 3.11 --script plugins/atm-bd-orchestration/skills/atm-bd-orchestration/scripts/assignment-gates.py --help

test:
    cd plugins/atm-bd-orchestration && uv run --frozen pytest -q tests/console
    uv run --frozen --project plugins/atm-bd-orchestration pytest -q .github/scripts/tests
    cd plugins/atm-bd-orchestration && uv run --frozen python tests/gen_manifest.py --check
    cd plugins/atm-bd-orchestration && ATM_TEST_BD="$(../../.github/scripts/build-embedded-bd.sh)" uv run --frozen python -m pytest -q -rs --ignore=tests/console
