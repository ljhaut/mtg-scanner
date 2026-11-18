import gzip
import json
import tempfile
import unittest
from pathlib import Path

from services.scryfall import _download_uri, _iter_downloaded_cards


class ScryfallBulkDataTests(unittest.TestCase):
    def test_prefers_current_jsonl_download_uri(self):
        metadata = {
            "jsonl_download_uri": "https://example.com/cards.jsonl.gz",
            "download_uri": "https://example.com/cards.json",
        }

        self.assertEqual(_download_uri(metadata), metadata["jsonl_download_uri"])

    def test_missing_download_uri_has_clear_error(self):
        with self.assertRaisesRegex(RuntimeError, "did not contain a download URI"):
            _download_uri({"type": "default_cards"})

    def test_reads_gzipped_json_lines(self):
        cards = [{"id": "first"}, {"id": "second"}]
        with tempfile.NamedTemporaryFile(suffix=".jsonl.gz") as destination:
            with gzip.open(destination.name, "wt", encoding="utf-8") as output:
                for card in cards:
                    output.write(json.dumps(card) + "\n")

            actual = list(
                _iter_downloaded_cards(
                    {"jsonl_download_uri": "https://example.com/cards.jsonl.gz"},
                    Path(destination.name),
                )
            )

        self.assertEqual(actual, cards)

    def test_reads_legacy_json_array(self):
        cards = [{"id": "first"}, {"id": "second"}]
        with tempfile.NamedTemporaryFile(suffix=".json") as destination:
            Path(destination.name).write_text(json.dumps(cards), encoding="utf-8")
            actual = list(_iter_downloaded_cards({}, Path(destination.name)))

        self.assertEqual(actual, cards)
