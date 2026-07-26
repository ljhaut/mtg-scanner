import unittest

import cv2
import numpy as np
from PIL import Image

from scanner.image_processing import (
    RECTIFIED_CARD_SIZE,
    crop_art_region,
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


if __name__ == "__main__":
    unittest.main()
