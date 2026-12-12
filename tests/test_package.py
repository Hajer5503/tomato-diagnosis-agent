"""Phase 0 sanity check: the package is installed and importable."""

import tomato_agent


def test_package_has_version():
    assert tomato_agent.__version__ == "0.1.0"
