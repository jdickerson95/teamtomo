"""Tests for the setup skill's check_env.py."""

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "skills" / "setup" / "scripts" / "check_env.py"


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=True,
    )


def test_help():
    assert "--json" in run("--help").stdout


def test_json_report(tmp_path, monkeypatch):
    config = tmp_path / "config.toml"
    monkeypatch.setenv("TEAMTOMO_PLUGINS_CONFIG", str(config))
    report = json.loads(run("--json").stdout)
    assert report["python"]["executable"] == sys.executable
    assert report["config"] == {"path": str(config), "exists": False}
    for status in report["workflows"].values():
        assert status["ready"] == (not status["missing"])
        assert all(report["packages"][name] is None for name in status["missing"])


def test_summary_lists_every_workflow():
    out = run().stdout
    report = json.loads(run("--json").stdout)
    for workflow in report["workflows"]:
        assert workflow in out
