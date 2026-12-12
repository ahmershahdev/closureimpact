import tomllib
from importlib.metadata import metadata, version
from pathlib import Path


def test_citation_and_installed_version_match() -> None:
    repo = Path(__file__).resolve().parents[1]
    with (repo / "pyproject.toml").open("rb") as configuration:
        project = tomllib.load(configuration)["project"]
    citation = (repo / "CITATION.cff").read_text(encoding="utf-8").splitlines()
    assert project["version"] == version("closureimpact")
    assert "cff-version: 1.2.0" in citation
    assert f"version: {project['version']}" in citation
    assert "license: MIT" in citation
    assert project["license"] == "MIT"
    assert project["license-files"] == ["LICENSE"]
    installed = metadata("closureimpact")
    assert installed["License-Expression"] == "MIT"
    assert installed.get_all("License-File") == ["LICENSE"]
    assert (repo / "LICENSE").read_text(encoding="utf-8").startswith("MIT License\n")
    readme = (repo / "README.md").read_text(encoding="utf-8")
    assert "[MIT License](LICENSE)" in readme
