import tomllib
from importlib.metadata import version
from pathlib import Path

import closureimpact


def test_package_installs_with_version() -> None:
    project = Path(__file__).resolve().parents[1] / "pyproject.toml"
    assert (
        version("closureimpact")
        == tomllib.loads(project.read_text(encoding="utf-8"))["project"]["version"]
    )
    assert closureimpact.__doc__
