import unittest

from bean_detector import BeanDetection
from evaluate_detector import count_matches


class CountMatchesTests(unittest.TestCase):
    def test_only_one_duplicate_prediction_matches_a_ground_truth_box(self):
        ground_truth = [(0.0, 0.0, 100.0, 100.0)]
        detections = [
            BeanDetection(0, 0, 100, 100, 0.9),
            BeanDetection(2, 2, 98, 98, 0.8),
        ]

        self.assertEqual(count_matches(ground_truth, detections, 0.5), (1, 1, 0))

    def test_unmatched_ground_truth_is_reported_as_a_miss(self):
        ground_truth = [
            (0.0, 0.0, 100.0, 100.0),
            (200.0, 200.0, 300.0, 300.0),
        ]
        detections = [BeanDetection(0, 0, 100, 100, 0.9)]

        self.assertEqual(count_matches(ground_truth, detections, 0.5), (1, 0, 1))


if __name__ == "__main__":
    unittest.main()
