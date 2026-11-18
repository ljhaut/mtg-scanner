import unittest
from unittest import mock

import cv2
import numpy as np
from PIL import Image

from scanner.image_processing import (
    RECTIFIED_CARD_SIZE,
    crop_art_region,
    ocr_masks_for_image,
    rectify_card_from_mask,
)


class ImageProcessingTests(unittest.TestCase):
    def test_rectifies_rotated_card_mask(self):
        image_array = np.zeros((600, 800, 3), dtype=np.uint8)
        image_array[:, :] = (20, 40, 60)
        mask = np.zeros((600, 800), dtype=np.uint8)
        box = cv2.boxPoints(((400, 300), (300, 420), 17)).astype(np.int32)
        cv2.fillConvexPoly(mask, box, 1)

        rectified = rectify_card_from_mask(Image.fromarray(image_array), mask)

        self.assertIsNotNone(rectified)
        self.assertEqual(rectified.size, RECTIFIED_CARD_SIZE)

    def test_art_crop_is_smaller_than_card(self):
        card = Image.new("RGB", RECTIFIED_CARD_SIZE)
        art = crop_art_region(card)
        self.assertLess(art.width, card.width)
        self.assertLess(art.height, card.height)
        self.assertGreater(art.width, 0)
        self.assertGreater(art.height, 0)

    def test_ocr_failure_blanks_partial_results(self):
        image = Image.new("RGB", (40, 40))
        mask = np.ones((40, 40), dtype=np.uint8)

        results = {"masks": [mask, mask, mask]}
        mock_ocr = mock.MagicMock()

        valid_line = ([], ("Mana Leak", 0.9))
        malformed_line = ([], ("bogus", float("nan")))
        malformed = ([[valid_line, malformed_line]], None, None)
        valid = ([[valid_line]], None, None)

        with (
            mock.patch(
                "scanner.image_processing.segmented_image_data_url",
                return_value="data:image/webp;base64,valid",
            ),
            mock.patch(
                "scanner.image_processing.rectify_card_from_mask",
                return_value=Image.new("RGB", RECTIFIED_CARD_SIZE),
            ),
            mock.patch(
                "scanner.image_processing.read_card_name_from_roi",
                side_effect=[
                    RuntimeError("OCR engine crash"),
                    malformed,
                    valid,
                ],
            ),
            self.assertLogs("scanner.image_processing", level="ERROR") as log_cm,
        ):
            result = ocr_masks_for_image(image, results, ocr=mock_ocr)

            self.assertEqual(len(result), 3)

            # Mask 0: RuntimeError -> texts blank
            self.assertEqual(result[0]["text"], "")
            self.assertEqual(result[0]["texts"], [])
            self.assertEqual(result[0]["card_image"], "data:image/webp;base64,valid")
            self.assertIsNotNone(result[0]["_rectified_image"])

            # Mask 1: Malformed line (NaN score) -> ValueError -> texts blank
            self.assertEqual(result[1]["text"], "")
            self.assertEqual(result[1]["texts"], [])
            self.assertEqual(result[1]["card_image"], "data:image/webp;base64,valid")
            self.assertIsNotNone(result[1]["_rectified_image"])

            # Mask 2: Valid line -> texts preserved
            self.assertEqual(result[2]["text"], "Mana Leak")
            self.assertEqual(
                result[2]["texts"], [{"text": "Mana Leak", "confidence": 0.9}]
            )
            self.assertEqual(result[2]["card_image"], "data:image/webp;base64,valid")
            self.assertIsNotNone(result[2]["_rectified_image"])

            # Verify logs captured the exceptions
            self.assertIn("OCR failed for mask 0", log_cm.output[0])
            self.assertIn("OCR failed for mask 1", log_cm.output[1])

    def test_invalid_crop_is_skipped(self):
        image = Image.new("RGB", (800, 600), (255, 255, 255))
        mask = np.zeros((600, 800), dtype=np.uint8)
        # Empty mask - no valid crop
        results = {"masks": [mask]}
        mock_ocr = mock.MagicMock()

        with (
            mock.patch(
                "scanner.image_processing.segmented_image_data_url",
                return_value=None,
            ),
            mock.patch(
                "scanner.image_processing.rectify_card_from_mask",
                return_value=None,
            ),
        ):
            result = ocr_masks_for_image(image, results, ocr=mock_ocr)
            self.assertEqual(len(result), 0)


if __name__ == "__main__":
    unittest.main()
