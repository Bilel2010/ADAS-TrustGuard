import importlib
import importlib.metadata
import importlib.util
from pathlib import Path
import sys
import pytest

pytestmark = pytest.mark.environment
SPEC = importlib.util.spec_from_file_location("check_environment", Path(__file__).resolve().parents[1] / "scripts/check_environment.py")
assert SPEC is not None and SPEC.loader is not None
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)


def test_python_target_version():
    assert sys.version_info[:2] == (3, 11)


def test_all_dependencies_import():
    for dist, module in check.DEPENDENCIES.items():
        assert importlib.import_module(module) is not None
        assert importlib.metadata.version(dist)


def test_virtual_can_smoke():
    check.can_smoke()


def test_isolation_forest_smoke():
    check.ml_smoke()
