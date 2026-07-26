import unittest
from uuid import uuid4

import numpy as np

from services.visual_matching import (
    GlobalVisualSearchIndex,
    embedding_to_bytes,
    rank_visual_candidates,
)


def _candidate(card_id):
    return {"id": card_id, "score": 1.0}


def _entry(card_id, art, full_card=None):
    return {
        "card_id": card_id,
        "art_embedding": embedding_to_bytes(art),
        "full_card_embedding": embedding_to_bytes(
            full_card if full_card is not None else art
        ),
    }


class VisualMatchingTests(unittest.TestCase):
    def test_global_index_returns_unique_nearest_cards(self):
        best_id = uuid4()
        other_id = uuid4()
        search_index = GlobalVisualSearchIndex()
        search_index.load(
            [
                {
                    "card_id": other_id,
                    "art_embedding": embedding_to_bytes(
                        np.array([0.0, 1.0], dtype=np.float32)
                    ),
                },
                {
                    "card_id": best_id,
                    "art_embedding": embedding_to_bytes(
                        np.array([1.0, 0.0], dtype=np.float32)
                    ),
                },
                {
                    "card_id": best_id,
                    "art_embedding": embedding_to_bytes(
                        np.array([0.99, 0.01], dtype=np.float32)
                    ),
                },
            ]
        )

        results = search_index.search(np.array([1.0, 0.0], dtype=np.float32), limit=2)

        self.assertEqual(results, [best_id, other_id])

    def test_empty_global_index_returns_no_candidates(self):
        search_index = GlobalVisualSearchIndex()
        self.assertEqual(
            search_index.search(np.array([1.0, 0.0], dtype=np.float32)), []
        )

    def test_returns_confident_unique_match(self):
        best_id = uuid4()
        other_id = uuid4()
        query = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        ranked, status, suggested = rank_visual_candidates(
            [_candidate(other_id), _candidate(best_id)],
            [
                _entry(other_id, np.array([0.0, 1.0, 0.0], dtype=np.float32)),
                _entry(best_id, query),
            ],
            query,
            query,
        )
        self.assertEqual(status, "confident")
        self.assertEqual(suggested, best_id)
        self.assertEqual(ranked[0]["id"], best_id)

    def test_identical_reference_art_is_ambiguous(self):
        first_id = uuid4()
        second_id = uuid4()
        art = np.array([1.0, 0.0], dtype=np.float32)
        ranked, status, suggested = rank_visual_candidates(
            [_candidate(first_id), _candidate(second_id)],
            [
                _entry(first_id, art),
                _entry(second_id, art),
            ],
            art,
            art,
        )
        self.assertEqual(len(ranked), 2)
        self.assertEqual(status, "ambiguous")
        self.assertEqual(suggested, ranked[0]["id"])

    def test_low_confidence_still_suggests_top_visual_match(self):
        card_id = uuid4()
        query = np.array([1.0, 0.0], dtype=np.float32)
        weak_reference = np.array([0.0, 1.0], dtype=np.float32)

        ranked, status, suggested = rank_visual_candidates(
            [_candidate(card_id)],
            [_entry(card_id, weak_reference)],
            query,
            query,
        )

        self.assertEqual(status, "low_confidence")
        self.assertEqual(suggested, card_id)
        self.assertEqual(ranked[0]["id"], card_id)

    def test_missing_index_degrades_cleanly(self):
        ranked, status, suggested = rank_visual_candidates(
            [_candidate(uuid4())],
            [],
            np.array([1.0, 0.0], dtype=np.float32),
            np.array([1.0, 0.0], dtype=np.float32),
        )
        self.assertEqual(status, "visual_index_unavailable")
        self.assertIsNone(suggested)
        self.assertIsNone(ranked[0]["visual_score"])


if __name__ == "__main__":
    unittest.main()
