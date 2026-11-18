import asyncio
import threading
import time
import unittest
from unittest.mock import patch

from anyio import move_on_after

from services import scan_work


class TestScanCancellation(unittest.IsolatedAsyncioTestCase):
    async def test_cancellation_shield(self):
        worker_finished = threading.Event()

        def worker():
            time.sleep(0.1)
            worker_finished.set()

        original_shield = asyncio.shield
        shield_call_count = 0

        def counting_shield(*args, **kwargs):
            nonlocal shield_call_count
            shield_call_count += 1
            return original_shield(*args, **kwargs)

        with patch.object(scan_work.asyncio, "shield", side_effect=counting_shield):
            with move_on_after(0.02) as scope:
                await scan_work.run_scan_work(worker)

        self.assertTrue(scope.cancel_called)
        self.assertTrue(worker_finished.is_set())
        self.assertLessEqual(shield_call_count, 3)


if __name__ == "__main__":
    unittest.main()
