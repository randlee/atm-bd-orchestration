#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["atm-bd>=0.25.2", "pydantic>=2", "pyyaml", "sc-compose>=1.9.0", "sc-composer-beads>=1.9.0"]
# ///
# pyright: strict
"""Check an installed atm-bd-orchestration copy against the atm-bd install record, with only the standard library.

    python3 atm-hook-doctor.py [--dest <.claude dir>]   one ok|modified|missing|extra line per path, PASS|FAIL
    python3 atm-hook-doctor.py doctor                   the doctor hook: request on stdin, reply on stdout

`atm-bd install atm-bd-orchestration` records the sha256 of every file it copied in <repo>/.atm-bd/installed.toml,
under [atm-bd.plugins.atm-bd-orchestration]. A repository with no such record fails closed.
"""
import argparse
import hashlib
import json
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import TypeAlias, TypedDict, cast

RECORD = ".atm-bd/installed.toml"
# atm-bd installs the skills' templates, formulas, references... once under .atm-bd/<profile>/ (ANC-025, ANC-146).
# Spelled out here because this doctor runs alone on the standard library (skill_assets.py has the same root).
ASSET_ROOT = Path(".atm-bd/atm-bd-orchestration")
ASSET_KINDS = ("templates", "formulas", "roles")  # G7: prose kinds are in the skill folder
PLUGIN = "atm-bd-orchestration"
FIX = f"atm-bd install {PLUGIN}"
CODES = {"modified": "skill_file_modified", "missing": "skill_file_missing", "extra": "skill_file_extra"}
JsonValue: TypeAlias = None | bool | int | float | str | list["JsonValue"] | dict[str, "JsonValue"]


class RecordError(ValueError):
    """The install record exists but holds no sha256 table for this plugin."""


@dataclass(frozen=True)
class DoctorRequest:
    hook: str


class Finding(TypedDict):
    severity: str
    code: str
    message: str
    remediation: str


class DoctorReply(TypedDict):
    success: bool
    message: str
    findings: list[Finding]


def _table(value: object, key: str) -> dict[str, object] | None:
    table = cast(dict[str, object], value).get(key) if isinstance(value, dict) else None
    return cast(dict[str, object], table) if isinstance(table, dict) else None


def parse_record(value: dict[str, object], record_path: Path) -> dict[str, str]:
    """The repository-relative path -> sha256 table atm-bd recorded for this plugin."""
    hashes = _table(_table(_table(value, "atm-bd"), "plugins"), PLUGIN)
    hashes = _table(hashes, "sha256")
    if hashes is None or not all(isinstance(digest, str) for digest in hashes.values()):
        raise RecordError(f"{record_path} has no [atm-bd.plugins.{PLUGIN}] sha256 table")
    return {path: str(digest) for path, digest in hashes.items()}


def parse_doctor_request(value: JsonValue) -> DoctorRequest | None:
    """Parse the only supported hook request shape before using its operation."""
    if not isinstance(value, dict):
        return None
    hook = value.get("hook")
    if not isinstance(hook, str) or hook != "doctor":
        return None
    return DoctorRequest(hook)



def install_folder() -> Path:
    """<repo>/.claude: this script is <install folder>/skills/atm-bd-orchestration/scripts/atm-hook-doctor.py."""
    return Path(__file__).resolve().parents[3]


def _shipped(directory: Path) -> set[Path]:
    return {path for path in directory.rglob("*")
            if path.is_file() and "__pycache__" not in path.relative_to(directory).parts and path.suffix != ".pyc"}


def check(dest: Path) -> list[tuple[str, str]] | None:
    """(status, repository-relative path) per recorded path under `dest` and per extra file in a recorded skill
    directory, sorted by path; None when the repository has no install record."""
    repo = dest.parent
    record_path = repo / RECORD
    if not record_path.is_file():
        return None
    try:
        hashes = parse_record(tomllib.loads(record_path.read_text(encoding="utf-8")), record_path)
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise RecordError(f"{record_path} is not readable: {error!r}") from error
    assets = tuple(f"{(ASSET_ROOT / kind).as_posix()}/" for kind in ASSET_KINDS)
    recorded = {path: digest for path, digest in hashes.items() if path.startswith((dest.name + "/", *assets))}
    prefix = dest.name + "/skills/"
    skill_dirs = {path[len(prefix):].split("/", 1)[0] for path in recorded if path.startswith(prefix) and path.count("/") >= 3}
    present = {path.relative_to(repo).as_posix() for name in skill_dirs if (dest / "skills" / name).is_dir()
               for path in _shipped(dest / "skills" / name)}
    present |= {path.relative_to(repo).as_posix() for kind in ASSET_KINDS if (repo / ASSET_ROOT / kind).is_dir()
                for path in _shipped(repo / ASSET_ROOT / kind)}
    overlays = f"{(ASSET_ROOT / 'roles').as_posix()}/"  # roles/*.repo.md: the repo's own role extensions, not installed files
    present = {path for path in present if not (path.startswith(overlays) and path.endswith(".repo.md"))}
    results: list[tuple[str, str]] = []
    for path in sorted(recorded.keys() | present):
        file = repo / path
        if path not in recorded:
            results.append(("extra", path))
        elif not file.is_file():
            results.append(("missing", path))
        else:
            results.append(("ok" if hashlib.sha256(file.read_bytes()).hexdigest() == recorded[path] else "modified", path))
    return results


def doctor() -> DoctorReply:
    """The doctor hook contract reply: success, message, findings."""
    dest = install_folder()
    try:
        results = check(dest)
    except RecordError as error:
        return {"success": False, "message": str(error),
                "findings": [{"severity": "error", "code": "install_record_unreadable", "message": str(error),
                              "remediation": FIX}]}
    if results is None:
        return {"success": False, "message": f"{dest.parent / RECORD} is missing; the install cannot be checked",
                "findings": [{"severity": "error", "code": "install_record_missing",
                              "message": f"missing {RECORD} in {dest.parent}", "remediation": FIX}]}
    findings: list[Finding] = [{"severity": "error", "code": CODES[status], "message": f"{status} {path}", "remediation": FIX}
                for status, path in results if status != "ok"]
    if findings:
        return {"success": False, "message": f"{len(findings)} skill file(s) differ from {RECORD}", "findings": findings}
    return {"success": True, "message": f"{len(results)} skill file(s) match {RECORD}", "findings": []}


def _doctor_mode() -> int:
    try:
        request: JsonValue = json.loads(sys.stdin.read())
    except json.JSONDecodeError:
        print(json.dumps({
            "success": False,
            "message": "doctor request must be valid JSON",
            "findings": [{"severity": "error", "code": "request_invalid",
                          "message": "doctor request must be valid JSON",
                          "remediation": 'send a JSON object with "hook": "doctor"'}],
        }))
        return 2
    typed_request = parse_doctor_request(request)
    if typed_request is None or typed_request.hook != "doctor":
        message = 'doctor request must be an object with "hook": "doctor"'
        print(json.dumps({
            "success": False,
            "message": message,
            "findings": [{"severity": "error", "code": "request_invalid", "message": message,
                          "remediation": 'send a JSON object with "hook": "doctor"'}],
        }))
        return 2
    print(json.dumps(doctor()))
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["doctor"] and len(argv) == 1:
        return _doctor_mode()
    parser = argparse.ArgumentParser(prog="atm-hook-doctor.py", description=__doc__.splitlines()[0] if __doc__ else "")
    parser.add_argument("--dest", type=Path, help="the installed .claude directory (default: this install)")
    args = parser.parse_args(argv)
    dest = (args.dest or install_folder()).expanduser().resolve()
    try:
        results = check(dest)
    except RecordError as error:
        print(f"unreadable {RECORD}: {error}")
        print("FAIL")
        return 1
    if results is None:
        print(f"missing {RECORD}")
        print("FAIL")
        return 1
    for status, path in results:
        print(f"{status} {path}")
    passed = bool(results) and all(status == "ok" for status, _path in results)
    print("PASS" if passed else "FAIL")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
