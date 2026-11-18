import asyncio
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from api import scan
from database.connection import get_db


class ObservedLock(asyncio.Lock):
    def __init__(self):
        super().__init__()
        self.waiting = asyncio.Event()

    async def acquire(self):
        if self.locked():
            self.waiting.set()
        return await super().acquire()


class ScanWorkTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        app = FastAPI()
        app.include_router(scan.scan_router)
        app.state.device = "cpu"
        self.models = SimpleNamespace(
            scan_lock=ObservedLock(),
            sam3_model=None,
            sam3_processor=None,
            ocr=None,
            visual_model=None,
        )
        app.state.ai_models = self.models
        app.dependency_overrides[get_db] = lambda: None

        @app.get("/ping")
        async def ping():
            return {"ready": True}

        self.client = AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        )
        self.addAsyncCleanup(self.client.aclose)

    async def upload(self, name="a.png"):
        return await self.client.post(
            "/image-upload", files={"file": (name, b"mock", "image/png")}
        )

    async def test_waiting_scan_stays_queued_during_cancellation(self):
        entered = asyncio.Event()
        release = threading.Event()
        second_entered = threading.Event()
        loop = asyncio.get_running_loop()

        def detect(file, **_kwargs):
            if file.filename == "a.png":
                loop.call_soon_threadsafe(entered.set)
                if not release.wait(5):
                    raise RuntimeError("Test did not release first worker")
            else:
                second_entered.set()
            return []

        with patch.object(scan, "detect_cards", side_effect=detect):
            first = asyncio.create_task(self.upload())
            tasks = [first]
            try:
                await asyncio.wait_for(entered.wait(), 2)
                second = asyncio.create_task(self.upload("b.png"))
                tasks.append(second)
                await asyncio.wait_for(self.models.scan_lock.waiting.wait(), 2)
                first.cancel()
                await asyncio.sleep(0)
                first.cancel()
                response = await asyncio.wait_for(self.client.get("/ping"), 2)
                self.assertEqual(response.json(), {"ready": True})
                self.assertFalse(first.done())
                self.assertFalse(second_entered.is_set())
                release.set()
                with self.assertRaises(asyncio.CancelledError):
                    await asyncio.wait_for(first, 2)
                self.assertEqual((await asyncio.wait_for(second, 2)).status_code, 200)
                self.assertTrue(second_entered.is_set())
            finally:
                release.set()
                await asyncio.gather(*tasks, return_exceptions=True)

    async def test_next_scan_can_run_after_detection_error(self):
        with patch.object(
            scan, "detect_cards", side_effect=[ValueError("bad image"), []]
        ):
            self.assertEqual((await self.upload()).status_code, 400)
            self.assertEqual((await self.upload()).status_code, 200)

    async def test_empty_ocr_still_attempts_artwork_search(self):
        rectified = object()
        self.models.visual_model = Mock()
        self.models.visual_model.embed_card.return_value = (object(), object())
        self.models.global_visual_index = Mock(is_loaded=True)
        self.models.global_visual_index.search.return_value = []
        row = {
            "mask_index": 0,
            "text": "",
            "texts": [],
            "card_image": "data:image/webp;base64,mock",
            "_rectified_image": rectified,
        }
        with patch.object(scan, "detect_cards", return_value=[row]):
            response = await self.upload()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["results"][0]["text"], "")
        self.models.visual_model.embed_card.assert_called_once_with(rectified)
        self.models.global_visual_index.search.assert_called_once()
