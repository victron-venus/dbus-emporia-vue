"""Keep the coverage scope equal to the code this repository owns.

The release renderer writes toolkit files into ``scripts/``; each one opens with
the vendor marker below. ``.coveragerc`` omits those files so the published
percentage measures maintained code rather than the toolkit copy, which is
tested where it is written. The two records can drift in either direction: a
re-render that adds a file would measure it at whatever the toolkit's own suite
never reaches here, and a stale entry would hide a file this repository owns.
"""

import configparser
import fnmatch
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR_MARKER = "# Vendored release toolkit"
HEADER_LINES = 6


def omit_patterns() -> list[str]:
    config = configparser.ConfigParser(interpolation=None)
    config.read(ROOT / ".coveragerc")
    return config["run"]["omit"].split() + config["report"]["omit"].split()


def is_measured(path: Path) -> bool:
    relative = "/" + path.relative_to(ROOT).as_posix()
    return not any(fnmatch.fnmatch(relative, pattern) for pattern in omit_patterns())


def tracked_python(prefix: str) -> list[Path]:
    names = subprocess.check_output(["git", "ls-files", "-z", prefix], cwd=ROOT, text=True)
    return [ROOT / name for name in names.split("\0") if name.endswith(".py")]


def is_vendored(path: Path) -> bool:
    header = path.read_text().splitlines()[:HEADER_LINES]
    return any(VENDOR_MARKER in line for line in header)


def test_scripts_are_measured_if_and_only_if_owned():
    scripts = tracked_python("scripts")
    owned = {path for path in scripts if not is_vendored(path)}
    vendored = {path for path in scripts if is_vendored(path)}

    assert owned, "the repository's own scripts must stay measured"
    assert vendored, "the release renderer writes toolkit files into scripts/"
    assert {path for path in scripts if is_measured(path)} == owned


def test_no_vendored_file_is_measured():
    vendored = [path for path in tracked_python(".") if is_vendored(path)]

    assert vendored
    assert [path for path in vendored if is_measured(path)] == []


def test_coverage_threshold_stays_at_the_reviewed_bar():
    config = configparser.ConfigParser(interpolation=None)
    config.read(ROOT / ".coveragerc")

    assert config["report"]["fail_under"] == "80"
