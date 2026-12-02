from importlib import import_module
from pathlib import Path
import json
import tomllib
import pytest
from trustguard import MILESTONE, PROJECT_NAME, __version__
from trustguard.__main__ import main

ROOT = Path(__file__).resolve().parents[1]


def test_project_identity():
    assert (PROJECT_NAME, MILESTONE, __version__) == ("ADAS TrustGuard", "J01", "0.1.0")


def test_entrypoint(capsys):
    main()
    assert "[OK] Package initialized" in capsys.readouterr().out


@pytest.mark.parametrize("module", ["simulation", "sensors", "communication", "fault_injection", "adas", "ai", "safety", "evaluation"])
def test_future_module_import(module):
    assert import_module(f"trustguard.{module}").__doc__


def test_required_files():
    for path in ["README.md", "requirements.txt", "environment.yml", "pyproject.toml", ".gitignore", "scripts/setup.ps1", "scripts/test.ps1", "scripts/check_environment.py", "docs/jalon_01.md"]:
        assert (ROOT / path).is_file(), path


def test_required_directories():
    for path in ["configs", "scenarios", "data/raw", "data/processed", "models", "dashboard", "reports/figures", "reports/test_results", "tests/unit", "tests/integration", "tests/system"]:
        assert (ROOT / path).is_dir(), path


def test_pyproject():
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["project"]["version"] == __version__
    assert data["project"]["requires-python"] == ">=3.11,<3.12"


def test_vscode_configuration():
    settings = json.loads((ROOT / ".vscode/settings.json").read_text(encoding="utf-8"))
    assert settings["python.testing.pytestEnabled"] is True


def test_conda_definition():
    text = (ROOT / "environment.yml").read_text(encoding="utf-8")
    assert "name: adas-trustguard-py311" in text
    assert "python=3.11" in text
    assert "-r requirements.txt" in text
