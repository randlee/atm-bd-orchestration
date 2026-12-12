"""The profile README ships inside the wheel (Rand, 11 Dec: every atm-bd profile supplies its README in its package)."""
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("uv") is None, reason="uv builds the wheel")
def test_wheel_ships_the_profile_readme(tmp_path: Path) -> None:
    # sdist then wheel from it: a stale in-tree build/ directory cannot leak files into the wheel.
    subprocess.run(["uv", "build", "--out-dir", str(tmp_path), str(PKG)],
                   check=True, capture_output=True, text=True, timeout=600)
    [wheel] = tmp_path.glob("atm_bd_orchestration-*.whl")
    with zipfile.ZipFile(wheel) as archive:
        shipped = archive.read("atm_bd_orchestration/README.md").decode("utf-8")
    assert shipped == (PKG / "README.md").read_text(encoding="utf-8")
