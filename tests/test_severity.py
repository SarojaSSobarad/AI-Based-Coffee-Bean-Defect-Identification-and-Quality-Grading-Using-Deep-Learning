import unittest

from severity import calculate_image_severity


class CalculateImageSeverityTests(unittest.TestCase):
    def test_example_counts_produce_image_totals(self):
        predicted_classes = (
            ["Full Black"] * 4
            + ["Full Sour"] * 6
            + ["Healthy"] * 50
            + ["Partial Black"] * 9
            + ["Partial Sour"] * 6
            + ["Severe Insect Damage"] * 10
            + ["Slight Insect Damage"] * 15
        )

        report = calculate_image_severity(predicted_classes)

        self.assertEqual(report["total_beans"], 100)
        self.assertEqual(report["healthy_beans"], 50)
        self.assertEqual(report["defective_beans"], 50)
        self.assertEqual(report["defect_prevalence_percent"], 50.0)
        self.assertEqual(report["category_1_equivalents"], 12)
        self.assertEqual(report["category_2_equivalents"], 6)
        self.assertEqual(report["total_equivalents"], 18)
        self.assertEqual(report["category_1_per_100_beans"], 12.0)
        self.assertEqual(report["category_2_per_100_beans"], 6.0)
        self.assertEqual(report["equivalent_rate_per_100_beans"], 18.0)
        self.assertEqual(report["grade"], "C")
        self.assertEqual(report["quality"], "Low Quality")
        self.assertIn("not an official sca", report["disclaimer"].lower())

    def test_equivalents_are_floored_separately_for_each_class(self):
        report = calculate_image_severity(
            ["Severe Insect Damage"] * 4
            + ["Partial Black"] * 2
            + ["Partial Sour"] * 2
            + ["Slight Insect Damage"] * 9
        )

        self.assertEqual(report["category_1_equivalents"], 0)
        self.assertEqual(report["category_2_equivalents"], 0)

    def test_all_healthy_beans_have_zero_defects(self):
        report = calculate_image_severity(["Healthy", "Healthy"])

        self.assertEqual(report["defective_beans"], 0)
        self.assertEqual(report["defect_prevalence_percent"], 0.0)
        self.assertEqual(report["total_equivalents"], 0)
        self.assertEqual(report["grade"], "A")

    def test_multi_bean_grade_thresholds(self):
        cases = (
            (5, 95, 5.0, "A", "High Quality"),
            (6, 94, 6.0, "B", "Moderate Quality"),
            (10, 90, 10.0, "B", "Moderate Quality"),
            (11, 89, 11.0, "C", "Low Quality"),
        )

        for defect_beans, healthy_beans, rate, grade, quality in cases:
            with self.subTest(rate=rate):
                report = calculate_image_severity(
                    ["Full Black"] * defect_beans + ["Healthy"] * healthy_beans
                )
                self.assertEqual(report["total_equivalents"], defect_beans)
                self.assertEqual(report["equivalent_rate_per_100_beans"], rate)
                self.assertEqual(report["grade"], grade)
                self.assertEqual(report["quality"], quality)

    def test_multi_bean_grade_normalizes_equivalents_by_detected_beans(self):
        six_equivalents = calculate_image_severity(
            ["Full Black"] * 6 + ["Healthy"] * 194
        )
        eleven_equivalents = calculate_image_severity(
            ["Full Black"] * 11 + ["Healthy"] * 189
        )

        self.assertEqual(six_equivalents["total_beans"], 200)
        self.assertEqual(six_equivalents["total_equivalents"], 6)
        self.assertEqual(six_equivalents["equivalent_rate_per_100_beans"], 3.0)
        self.assertEqual(six_equivalents["grade"], "A")
        self.assertEqual(eleven_equivalents["equivalent_rate_per_100_beans"], 5.5)
        self.assertEqual(eleven_equivalents["grade"], "B")

    def test_seven_bean_example_uses_per_100_equivalent_rate(self):
        report = calculate_image_severity(
            ["Healthy"] * 5 + ["Full Black", "Severe Insect Damage"]
        )

        self.assertEqual(report["total_beans"], 7)
        self.assertEqual(report["total_equivalents"], 1)
        self.assertEqual(report["equivalent_rate_per_100_beans"], 14.29)
        self.assertEqual(report["grade"], "C")
        self.assertEqual(report["quality"], "Low Quality")

    def test_single_bean_grades_follow_special_rule(self):
        cases = (
            ("Healthy", "A", "High Quality"),
            ("Partial Black", "B", "Moderate Quality"),
            ("Slight Insect Damage", "B", "Moderate Quality"),
            ("Full Black", "C", "Low Quality"),
            ("Severe Insect Damage", "C", "Low Quality"),
        )

        for class_name, grade, quality in cases:
            with self.subTest(class_name=class_name):
                report = calculate_image_severity([class_name])
                self.assertEqual(report["grade"], grade)
                self.assertEqual(report["quality"], quality)

    def test_empty_or_unknown_class_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            calculate_image_severity([])
        with self.assertRaises(ValueError):
            calculate_image_severity(["Broken"])


if __name__ == "__main__":
    unittest.main()
