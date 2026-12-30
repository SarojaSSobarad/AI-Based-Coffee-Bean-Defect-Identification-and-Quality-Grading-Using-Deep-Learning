import unittest
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import numpy as np

from bean_detector import (
    BeanDetection,
    _split_mask_boxes,
    detect_beans,
    suppress_duplicate_detections,
)


class SplitMaskBoxesTests(unittest.TestCase):
    def test_splits_a_mask_with_two_overlapping_beans(self):
        mask = np.zeros((160, 240), dtype=np.uint8)
        cv2.ellipse(mask, (84, 80), (50, 40), 0, 0, 360, 1, -1)
        cv2.ellipse(mask, (156, 80), (50, 40), 0, 0, 360, 1, -1)
        contours, _ = cv2.findContours(
            mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE,
        )
        points = contours[0].reshape(-1, 2)
        image = np.full((160, 240, 3), 220, dtype=np.uint8)
        image[mask > 0] = (70, 80, 90)

        boxes = _split_mask_boxes(points, (34, 40, 206, 120), image)

        self.assertEqual(len(boxes), 2)
        for center_x in (84, 156):
            self.assertEqual(
                sum(
                    x1 <= center_x <= x2 and y1 <= 80 <= y2
                    for x1, y1, x2, y2 in boxes
                ),
                1,
            )

    def test_keeps_a_single_elongated_bean_as_one_detection(self):
        mask = np.zeros((160, 240), dtype=np.uint8)
        cv2.ellipse(mask, (120, 80), (75, 38), 0, 0, 360, 1, -1)
        contours, _ = cv2.findContours(
            mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE,
        )
        points = contours[0].reshape(-1, 2)
        image = np.full((160, 240, 3), 220, dtype=np.uint8)
        image[mask > 0] = (70, 80, 90)

        boxes = _split_mask_boxes(points, (45, 42, 195, 118), image)

        self.assertEqual(len(boxes), 1)


class DetectBeansMergedMaskTests(unittest.TestCase):
    def test_splits_an_oversized_merged_mask_in_detection_pipeline(self):
        image_mask = np.zeros((160, 300), dtype=np.uint8)
        cv2.ellipse(image_mask, (74, 80), (50, 40), 0, 0, 360, 1, -1)
        cv2.ellipse(image_mask, (146, 80), (50, 40), 0, 0, 360, 1, -1)
        cv2.ellipse(image_mask, (258, 80), (20, 24), 0, 0, 360, 1, -1)
        contours, _ = cv2.findContours(
            image_mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE,
        )
        contours = list(contours)
        contours.sort(key=cv2.contourArea, reverse=True)
        masks = [contour.reshape(-1, 2) for contour in contours]
        raw_boxes = [cv2.boundingRect(contour) for contour in contours]
        raw_boxes = np.array(
            [
                (x, y, x + width, y + height)
                for x, y, width, height in raw_boxes
            ],
            dtype=np.float32,
        )

        class FakeTensor:
            def __init__(self, value):
                self.value = value

            def cpu(self):
                return self

            def numpy(self):
                return self.value

        class FakeBoxes:
            def __init__(self):
                self.xyxy = FakeTensor(raw_boxes)
                self.conf = FakeTensor(np.array([0.9, 0.8], dtype=np.float32))

            def __len__(self):
                return len(raw_boxes)

        result = SimpleNamespace(
            boxes=FakeBoxes(),
            masks=SimpleNamespace(xy=masks),
        )
        detector = SimpleNamespace(
            predict=lambda **kwargs: [result],
        )
        image = np.full((160, 300, 3), 220, dtype=np.uint8)
        image[image_mask > 0] = (70, 80, 90)

        with patch("bean_detector.get_detector", return_value=detector):
            detections = detect_beans(image)

        self.assertEqual(len(detections), 3)


class SuppressDuplicateDetectionsTests(unittest.TestCase):
    def test_reduces_ten_candidates_to_seven_beans(self):
        beans = [
            BeanDetection(0, 0, 100, 120, 0.2),
            BeanDetection(140, 0, 240, 120, 0.19),
            BeanDetection(280, 0, 380, 120, 0.18),
            BeanDetection(420, 0, 520, 120, 0.17),
            BeanDetection(0, 160, 100, 280, 0.16),
            BeanDetection(140, 160, 240, 280, 0.15),
            BeanDetection(280, 160, 380, 280, 0.14),
            BeanDetection(20, 20, 55, 60, 0.9),
            BeanDetection(300, 20, 350, 70, 0.8),
            BeanDetection(160, 180, 195, 220, 0.7),
        ]

        filtered = suppress_duplicate_detections(beans)

        self.assertEqual(len(beans), 10)
        self.assertEqual(len(filtered), 7)

    def test_removes_nested_and_overlapping_duplicates_but_keeps_neighbor(self):
        beans = [
            BeanDetection(0, 0, 100, 120, 0.2),
            BeanDetection(20, 20, 55, 60, 0.9),
            BeanDetection(4, 4, 98, 116, 0.1),
            BeanDetection(65, 0, 165, 120, 0.08),
        ]

        filtered = suppress_duplicate_detections(beans)

        self.assertEqual(
            {(bean.x1, bean.y1, bean.x2, bean.y2) for bean in filtered},
            {(0, 0, 100, 120), (65, 0, 165, 120)},
        )

    def test_prefers_larger_box_when_containment_is_strong(self):
        small = BeanDetection(25, 30, 75, 90, 0.95)
        full_bean = BeanDetection(0, 0, 100, 120, 0.4)

        filtered = suppress_duplicate_detections([small, full_bean])

        self.assertEqual(filtered, [full_bean])


if __name__ == "__main__":
    unittest.main()
