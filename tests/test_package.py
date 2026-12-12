from importlib.metadata import version

import closureimpact


def test_package_installs_with_version() -> None:
    assert version("closureimpact") == "0.1.0"
    assert closureimpact.__doc__
