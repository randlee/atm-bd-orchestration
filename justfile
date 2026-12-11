lint:
    cd apps/atm-bd-console && uv run --frozen ruff check src tests
    uv run --frozen --project apps/atm-bd-console pyright

# Provision the PEP 723 Python 3.11 script environment used by the offline runtime test.
warm-py311:
    uv run --python 3.11 --script plugins/atm-bd-orchestration/skills/atm-bd-orchestration/scripts/assignment-gates.py --help

test:
    cd apps/atm-bd-console && uv run --frozen pytest -q
    uv run --frozen --project apps/atm-bd-console pytest -q .github/scripts/tests
    cd plugins/atm-bd-orchestration && uv run --frozen --project ../../apps/atm-bd-console python tests/gen_manifest.py --check
    cd plugins/atm-bd-orchestration && ATM_TEST_BD="$(../../.github/scripts/build-embedded-bd.sh)" uv run --frozen --project ../../apps/atm-bd-console python -m pytest -q -rs
