from importlib.metadata import version

import closureimpact


def test_package_installs_with_version() -> None:
    assert version("closureimpact") == "1.0.0"
    assert closureimpact.__doc__
