import io
import unittest
from unittest.mock import Mock, patch

import numpy as np
from PIL import Image

from bean_detector import BeanDetection
from app import app, warmup_models


class AnalysisApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        image = Image.new("RGB", (100, 60), color=(235, 230, 220))
        image_bytes = io.BytesIO()
        image.save(image_bytes, format="JPEG")
        self.image_data = image_bytes.getvalue()

    def test_warmup_runs_detector_and_classifier_inference(self):
        model = Mock()

        with patch("app.detect_beans") as detector, patch(
            "app._get_model",
            return_value=model,
        ):
            warmup_models()

        detector.assert_called_once()
        model.predict.assert_called_once()
        self.assertEqual(model.predict.call_args.args[0].shape, (1, 224, 224, 3))

    def test_interface_pages_are_available(self):
        for path, page_heading in (
            ("/", b"Grade every bean."),
            ("/analyze", b"Analyze your"),
            ("/history", b"Analysis"),
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn(page_heading, response.data)

    def test_analysis_returns_annotations_and_image_based_statistics(self):
        detector_results = [
            BeanDetection(5, 5, 45, 50, 0.02),
            BeanDetection(52, 5, 95, 50, 0.01),
        ]
        model = Mock()
        model.predict.return_value = np.array(
            [
                [0.90, 0.01, 0.01, 0.02, 0.02, 0.02, 0.02],
                [0.01, 0.01, 0.90, 0.02, 0.02, 0.02, 0.02],
            ]
        )

        with patch("app.detect_beans", return_value=detector_results), patch(
            "app._get_model", return_value=model
        ):
            response = self.client.post(
                "/api/analyze",
                data={"image": (io.BytesIO(self.image_data), "sample.jpg")},
                content_type="multipart/form-data",
            )

        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertTrue(result["annotated_image"].startswith("data:image/jpeg;base64,"))
        self.assertEqual(result["summary"]["total_beans"], 2)
        self.assertEqual(result["summary"]["healthy_beans"], 1)
        self.assertEqual(result["summary"]["defect_prevalence_percent"], 50.0)
        self.assertEqual(result["summary"]["category_1_equivalents"], 1)
        self.assertEqual(result["summary"]["total_equivalents"], 1)
        self.assertEqual(result["summary"]["equivalent_rate_per_100_beans"], 50.0)
        self.assertEqual(result["summary"]["grade"], "C")
        self.assertEqual(result["summary"]["quality"], "Low Quality")
        self.assertEqual([bean["class_name"] for bean in result["beans"]], [
            "Full Black",
            "Healthy",
        ])
        self.assertEqual(result["beans"][0]["index"], 1)
        self.assertEqual(result["image_name"], "sample.jpg")
        self.assertEqual(result["detection_method"], "YOLOE segmentation")
        self.assertEqual(result["grade"], "C")
        self.assertEqual(result["good_beans"], 1)
        self.assertEqual(result["defective_beans"], 1)
        self.assertEqual(result["category1_equivalents"], 1)
        self.assertEqual(result["category2_equivalents"], 0)
        self.assertEqual(result["total_equivalents"], 1)
        self.assertEqual(result["equivalent_rate_per_100_beans"], 50.0)
        self.assertEqual(len(result["defect_table"]), 7)
        self.assertEqual(result["defect_table"][0]["class_name"], "Full Black")
        self.assertEqual(result["defect_table"][0]["equivalents"], 1)
        self.assertEqual(result["bean_table"][0]["bean_id"], 1)
        self.assertEqual(
            result["bean_table"][0]["classification_confidence"],
            result["beans"][0]["confidence"],
        )

    def test_no_detections_returns_clear_error_without_loading_classifier(self):
        with patch("app.detect_beans", return_value=[]), patch(
            "app._get_model"
        ) as get_model:
            response = self.client.post(
                "/api/analyze",
                data={"image": (io.BytesIO(self.image_data), "sample.jpg")},
                content_type="multipart/form-data",
            )

        self.assertEqual(response.status_code, 422)
        self.assertIn(
            "does not appear to contain coffee beans",
            response.get_json()["error"],
        )
        self.assertIn("Upload a clear", response.get_json()["error"])
        get_model.assert_not_called()

    def test_non_image_document_is_rejected_with_coffee_beans_guidance(self):
        response = self.client.post(
            "/api/analyze",
            data={"image": (io.BytesIO(b"%PDF-1.7"), "report.pdf")},
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("coffee beans", response.get_json()["error"])

    def test_unreadable_file_with_image_extension_is_rejected(self):
        response = self.client.post(
            "/api/analyze",
            data={"image": (io.BytesIO(b"%PDF-1.7"), "report.jpg")},
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("clear photo of coffee beans", response.get_json()["error"])

    def test_detector_runtime_failure_returns_json_error(self):
        with patch(
            "app.detect_beans",
            side_effect=OSError("PyTorch runtime was blocked"),
        ):
            response = self.client.post(
                "/api/analyze",
                data={"image": (io.BytesIO(self.image_data), "sample.jpg")},
                content_type="multipart/form-data",
            )

        self.assertEqual(response.status_code, 503)
        self.assertIn(
            "PyTorch runtime was blocked",
            response.get_json()["error"],
        )


if __name__ == "__main__":
    unittest.main()
