"""Tests for the CLI surface."""

from click.testing import CliRunner

from mimo_review.cli import cli


def test_cli_help():
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "mimo-codex-review" in result.output


def test_cli_review_unknown_target():
    runner = CliRunner()
    result = runner.invoke(cli, ["review", "/nonexistent/path/xyz"])
    assert result.exit_code == 2
    assert "unknown target" in result.output


def test_cli_stats_empty(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TRACKER_DB", str(tmp_path / "t.sqlite"))
    runner = CliRunner()
    result = runner.invoke(cli, ["stats"])
    assert result.exit_code == 0
    assert "Totals" in result.output


def test_cli_demo_invalid(tmp_path):
    runner = CliRunner()
    result = runner.invoke(cli, ["demo", str(tmp_path / "missing")])
    assert result.exit_code == 0
    assert "diff/patch" in result.output or "demo" in result.output
