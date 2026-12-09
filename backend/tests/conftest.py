import pytest

from online_test_support import staff_headers


@pytest.fixture
def test_client(online_client):
    online_client.headers.update(staff_headers(online_client))
    return online_client
