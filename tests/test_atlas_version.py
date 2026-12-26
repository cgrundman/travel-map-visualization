import pytest
from publishing.version import read_version, validate_version


def test_repository_version():
    assert read_version() == validate_version(read_version())


@pytest.mark.parametrize("value", ["v0.1.0", "0.1", "01.0.0", "../0.1.0", "0.1.0-beta", ""])
def test_invalid_version(value):
    with pytest.raises(ValueError):
        validate_version(value)
