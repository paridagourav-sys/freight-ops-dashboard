import pytest

from core.datasource import DummySource


@pytest.fixture(scope="session")
def source():
    return DummySource()
