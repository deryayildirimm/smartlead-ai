from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import close_old_connections, connections

from accounts.models import AuthAttemptWindow
from accounts.rate_limits import consume_limit


@pytest.mark.django_db(transaction=True)
def test_concurrent_first_attempts_cannot_bypass_shared_limit():
    barrier = Barrier(2)

    def attempt():
        close_old_connections()
        try:
            barrier.wait(timeout=5)
            return consume_limit("test-concurrent-auth-limit", 1)
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(attempt) for _ in range(2)]
        results = [future.result(timeout=10) for future in futures]
    assert sorted(results) == [False, True]
    assert AuthAttemptWindow.objects.get().attempts == 1
