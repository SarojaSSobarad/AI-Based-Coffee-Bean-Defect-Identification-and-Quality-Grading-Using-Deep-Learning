import base64
import io
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from flask import Flask, jsonify, render_template, request
from PIL import Image, UnidentifiedImageError

from bean_detector import IMAGE_SIZE as DETECTOR_IMAGE_SIZE, detect_beans
from severity import CLASS_NAMES, calculate_image_severity

PROJECT_DIR = Path(__file__).resolve().parent
IMAGE_SIZE = (224, 224)
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
MAX_IMAGE_PIXELS = 25_000_000
MAX_UPLOAD_BYTES = 50 * 1024 * 1024

DEFECT_DETAILS = {
    "Full Black": (1, 1),
    "Full Sour": (1, 1),
    "Severe Insect Damage": (1, 5),
    "Partial Black": (2, 3),
    "Partial Sour": (2, 3),
    "Slight Insect Damage": (2, 10),
}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES + 1024 * 1024

_model = None


def _get_model():
    global _model

    if _model is None:
        model_path = PROJECT_DIR / "coffee_bean_model_final.keras"
        if not model_path.is_file():
            model_path = PROJECT_DIR / "best_coffee_model.keras"
        if not model_path.is_file():
            raise FileNotFoundError(
                "No trained model found. Expected coffee_bean_model_final.keras "
                "or best_coffee_model.keras in the project folder."
            )

        import tensorflow as tf

        model = tf.keras.models.load_model(model_path)
        if model.input_shape[1:] != (224, 224, 3):
            raise ValueError(
                f"Expected a model input shape of (224, 224, 3), "
                f"got {model.input_shape[1:]}."
            )
        if model.output_shape[-1] != len(CLASS_NAMES):
            raise ValueError(
                f"Expected {len(CLASS_NAMES)} model classes, "
                f"got {model.output_shape[-1]}."
            )
        _model = model

    return _model


def warmup_models():
    """Load both models and run their first inference before serving requests."""
    detect_beans(
        np.zeros((DETECTOR_IMAGE_SIZE, DETECTOR_IMAGE_SIZE, 3), dtype=np.uint8)
    )
    model = _get_model()
    model.predict(np.zeros((1, *IMAGE_SIZE, 3), dtype=np.float32), verbose=0)


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/analyze")
def analyze_page():
    return render_template("analyze.html")


@app.get("/history")
def history_page():
    return render_template("history.html")


@app.post("/api/analyze")
def analyze():
    started_at = time.perf_counter()
    uploaded_file = request.files.get("image")
    if uploaded_file is None or not uploaded_file.filename:
        return jsonify(error="Choose a coffee bean image to analyze."), 400

    extension = uploaded_file.filename.rsplit(".", 1)
    if len(extension) != 2 or extension[1].lower() not in ALLOWED_EXTENSIONS:
        return jsonify(
            error=(
                "Unsupported file. Upload a JPG, JPEG, or PNG photo containing "
                "coffee beans."
            )
        ), 400

    try:
        image_data = uploaded_file.read(MAX_UPLOAD_BYTES + 1)
        if len(image_data) > MAX_UPLOAD_BYTES:
            return jsonify(error="Image must be 50 MB or smaller."), 413
        with Image.open(io.BytesIO(image_data)) as source_image:
            if source_image.width * source_image.height > MAX_IMAGE_PIXELS:
                return jsonify(error="The image is too large to analyze."), 400
            image_rgb = np.array(source_image.convert("RGB"), dtype=np.uint8)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        return jsonify(
            error=(
                "This file is not a readable JPG, JPEG, or PNG image. "
                "Upload a clear photo of coffee beans."
            )
        ), 400

    try:
        image_bgr = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)
        detections = detect_beans(image_bgr)
    except (
        FileNotFoundError,
        ImportError,
        RuntimeError,
        ValueError,
        OSError,
        AttributeError,
    ) as error:
        app.logger.error("Coffee bean detector is unavailable: %s", error)
        return jsonify(error=str(error)), 503

    if not detections:
        return jsonify(
            error=(
                "This image does not appear to contain coffee beans. "
                "Upload a clear JPG, JPEG, or PNG photo of visible coffee beans."
            )
        ), 422

    try:
        model = _get_model()
    except (FileNotFoundError, ValueError) as error:
        app.logger.error("Coffee bean classifier is unavailable: %s", error)
        return jsonify(error=str(error)), 503

    crops = []
    for bean in detections:
        crop = image_bgr[bean.y1:bean.y2, bean.x1:bean.x2]
        if crop.size == 0:
            app.logger.error("Detector returned an empty bean crop: %s", bean)
            return jsonify(error="A detected bean could not be cropped."), 500
        crop = cv2.resize(crop, IMAGE_SIZE, interpolation=cv2.INTER_AREA)
        crop_rgb = cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)
        crops.append(crop_rgb.astype(np.float32))

    predictions = model.predict(np.stack(crops), verbose=0)
    if predictions.shape != (len(detections), len(CLASS_NAMES)):
        app.logger.error(
            "Classifier returned an unexpected output shape: %s",
            predictions.shape,
        )
        return jsonify(error="The classifier returned an unexpected result."), 500

    beans = []
    annotated_image = image_bgr.copy()
    for index, (bean, probabilities) in enumerate(
        zip(detections, predictions),
        start=1,
    ):
        predicted_index = int(np.argmax(probabilities))
        class_name = CLASS_NAMES[predicted_index]
        confidence = float(probabilities[predicted_index]) * 100
        beans.append(
            {
                "index": index,
                "class_name": class_name,
                "confidence": round(confidence, 2),
                "detection_confidence": round(bean.confidence * 100, 2),
            }
        )

        color = (69, 145, 68) if class_name == "Healthy" else (35, 75, 204)
        cv2.rectangle(
            annotated_image,
            (bean.x1, bean.y1),
            (bean.x2, bean.y2),
            color,
            3,
        )
        label = f"#{index:02d} {class_name} {confidence:.0f}%"
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.6
        thickness = 2
        (label_width, label_height), baseline = cv2.getTextSize(
            label, font, font_scale, thickness
        )
        label_y = max(bean.y1, label_height + baseline + 8)
        cv2.rectangle(
            annotated_image,
            (bean.x1, label_y - label_height - baseline - 8),
            (bean.x1 + label_width + 12, label_y),
            color,
            cv2.FILLED,
        )
        cv2.putText(
            annotated_image,
            label,
            (bean.x1 + 6, label_y - baseline - 3),
            font,
            font_scale,
            (255, 255, 255),
            thickness,
            cv2.LINE_AA,
        )

    summary = calculate_image_severity(bean["class_name"] for bean in beans)
    max_dimension = max(annotated_image.shape[:2])
    if max_dimension > 1600:
        scale = 1600 / max_dimension
        annotated_image = cv2.resize(
            annotated_image,
            None,
            fx=scale,
            fy=scale,
            interpolation=cv2.INTER_AREA,
        )
    encoded, buffer = cv2.imencode(
        ".jpg",
        annotated_image,
        [cv2.IMWRITE_JPEG_QUALITY, 88],
    )
    if not encoded:
        app.logger.error("Could not encode the annotated coffee bean image.")
        return jsonify(error="Could not prepare the annotated image."), 500

    annotated_image_url = (
        "data:image/jpeg;base64,"
        + base64.b64encode(buffer.tobytes()).decode("ascii")
    )
    total_beans = summary["total_beans"]
    defect_table = []
    for class_name in CLASS_NAMES:
        is_healthy = class_name == "Healthy"
        category, ratio = DEFECT_DETAILS.get(class_name, (None, None))
        count = summary["class_counts"][class_name]
        defect_table.append(
            {
                "class_name": class_name,
                "category": category,
                "count": count,
                "percentage": round(count / total_beans * 100, 2),
                "ratio": ratio,
                "equivalents": count // ratio if ratio else None,
                "is_healthy": is_healthy,
            }
        )

    bean_table = [
        {
            "bean_id": bean["index"],
            "class_name": bean["class_name"],
            "category": DEFECT_DETAILS.get(bean["class_name"], (None, None))[0],
            "classification_confidence": bean["confidence"],
            "detection_confidence": bean["detection_confidence"],
        }
        for bean in beans
    ]
    good_pct = round(summary["healthy_beans"] / total_beans * 100, 2)

    return jsonify(
        annotated_image=annotated_image_url,
        annotated_image_url=annotated_image_url,
        summary=summary,
        beans=beans,
        image_name=Path(uploaded_file.filename).name,
        timestamp=datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z"),
        processing_time=round(time.perf_counter() - started_at, 2),
        detection_method="YOLOE segmentation",
        grading_mode="single_bean" if total_beans == 1 else "image_totals",
        grade=summary["grade"],
        grade_description=summary["quality"],
        total_beans=total_beans,
        good_beans=summary["healthy_beans"],
        defective_beans=summary["defective_beans"],
        good_pct=good_pct,
        defective_pct=summary["defect_prevalence_percent"],
        defect_prevalence=summary["defect_prevalence_percent"],
        category1_equivalents=summary["category_1_equivalents"],
        category2_equivalents=summary["category_2_equivalents"],
        total_equivalents=summary["total_equivalents"],
        equivalent_rate_per_100_beans=summary["equivalent_rate_per_100_beans"],
        defect_table=defect_table,
        bean_table=bean_table,
    )


@app.errorhandler(413)
def request_too_large(_error):
    return jsonify(error="Image must be 50 MB or smaller."), 413


if __name__ == "__main__":
    app.logger.info("Loading and warming image-analysis models...")
    warmup_models()
    app.logger.info("Image-analysis models are ready.")
    app.run(debug=False)
