import uuid

from app import security


def test_rate_limit_blocks_requests_after_limit():
    identity = str(uuid.uuid4())
    assert security.check_rate_limit(identity, "test", limit=1, window_seconds=60) is None
    assert security.check_rate_limit(identity, "test", limit=1, window_seconds=60) is not None
