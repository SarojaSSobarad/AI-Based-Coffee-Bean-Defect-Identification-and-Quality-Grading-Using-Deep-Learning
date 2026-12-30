"""Evaluate coffee bean localization against YOLO-format bounding boxes."""

import argparse
from math import isfinite
from pathlib import Path

import cv2

from bean_detector import BeanDetection, detect_beans


Box = tuple[float, float, float, float]
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}


def read_yolo_boxes(label_path: Path, image_width: int, image_height: int) -> list[Box]:
    """Read normalized YOLO boxes and convert them to image pixel coordinates."""
    boxes = []
    for line_number, line in enumerate(
        label_path.read_text(encoding="utf-8-sig").splitlines(),
        start=1,
    ):
        values = line.split()
        if not values:
            continue
        if len(values) != 5:
            raise ValueError(
                f"{label_path}:{line_number}: expected a YOLO box row "
                "with five values."
            )

        try:
            class_id, center_x, center_y, width, height = map(float, values)
        except ValueError as error:
            raise ValueError(
                f"{label_path}:{line_number}: expected numeric YOLO values."
            ) from error

        if (
            not all(isfinite(value) for value in (class_id, center_x, center_y, width, height))
            or class_id < 0
            or not class_id.is_integer()
            or not all(0 <= value <= 1 for value in (center_x, center_y, width, height))
            or width == 0
            or height == 0
        ):
            raise ValueError(
                f"{label_path}:{line_number}: invalid normalized YOLO box."
            )

        x1 = max(0.0, (center_x - width / 2) * image_width)
        y1 = max(0.0, (center_y - height / 2) * image_height)
        x2 = min(float(image_width), (center_x + width / 2) * image_width)
        y2 = min(float(image_height), (center_y + height / 2) * image_height)
        if x1 >= x2 or y1 >= y2:
            raise ValueError(
                f"{label_path}:{line_number}: box has no area inside the image."
            )
        boxes.append((x1, y1, x2, y2))

    return boxes


def intersection_over_union(left: Box, right: Box) -> float:
    """Return the intersection-over-union score for two pixel-coordinate boxes."""
    x1 = max(left[0], right[0])
    y1 = max(left[1], right[1])
    x2 = min(left[2], right[2])
    y2 = min(left[3], right[3])
    intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    left_area = max(0.0, left[2] - left[0]) * max(0.0, left[3] - left[1])
    right_area = max(0.0, right[2] - right[0]) * max(0.0, right[3] - right[1])
    union = left_area + right_area - intersection
    return intersection / union if union else 0.0


def count_matches(
    ground_truth: list[Box],
    detections: list[BeanDetection],
    iou_threshold: float,
) -> tuple[int, int, int]:
    """Return true positives, false positives, and false negatives."""
    if not 0 < iou_threshold <= 1:
        raise ValueError("IoU threshold must be greater than 0 and at most 1.")

    unmatched = set(range(len(ground_truth)))
    true_positives = 0
    for detection in sorted(detections, key=lambda item: item.confidence, reverse=True):
        if not unmatched:
            break
        detection_box = (
            detection.x1,
            detection.y1,
            detection.x2,
            detection.y2,
        )
        best_index = max(
            unmatched,
            key=lambda index: intersection_over_union(
                detection_box,
                ground_truth[index],
            ),
        )
        if (
            intersection_over_union(detection_box, ground_truth[best_index])
            >= iou_threshold
        ):
            true_positives += 1
            unmatched.remove(best_index)

    false_positives = len(detections) - true_positives
    false_negatives = len(ground_truth) - true_positives
    return true_positives, false_positives, false_negatives


def evaluate_split(
    dataset_root: Path,
    split: str,
    iou_threshold: float,
) -> dict[str, int | float]:
    image_dir = dataset_root / split / "images"
    label_dir = dataset_root / split / "labels"
    if not image_dir.is_dir() or not label_dir.is_dir():
        raise FileNotFoundError(
            f"Expected image and label directories under {dataset_root / split}."
        )

    image_paths = sorted(
        path for path in image_dir.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
    )
    if not image_paths:
        raise ValueError(f"No supported images found in {image_dir}.")

    image_stems = {path.stem for path in image_paths}
    label_stems = {
        path.stem for path in label_dir.glob("*.txt") if path.is_file()
    }
    missing_labels = image_stems - label_stems
    orphan_labels = label_stems - image_stems
    if missing_labels:
        examples = ", ".join(sorted(missing_labels)[:5])
        raise FileNotFoundError(
            f"{len(missing_labels)} images have no labels in {label_dir}: {examples}"
        )
    if orphan_labels:
        print(
            f"Warning: ignoring {len(orphan_labels)} label files without matching "
            f"images in {image_dir}."
        )

    totals = {
        "images": 0,
        "ground_truth": 0,
        "predictions": 0,
        "true_positives": 0,
        "false_positives": 0,
        "false_negatives": 0,
        "no_detection_images": 0,
    }
    for image_path in image_paths:
        image = cv2.imread(str(image_path))
        if image is None:
            raise OSError(f"Could not read dataset image: {image_path}")
        image_height, image_width = image.shape[:2]
        ground_truth = read_yolo_boxes(
            label_dir / f"{image_path.stem}.txt",
            image_width,
            image_height,
        )
        detections = detect_beans(image)
        true_positives, false_positives, false_negatives = count_matches(
            ground_truth,
            detections,
            iou_threshold,
        )

        totals["images"] += 1
        totals["ground_truth"] += len(ground_truth)
        totals["predictions"] += len(detections)
        totals["true_positives"] += true_positives
        totals["false_positives"] += false_positives
        totals["false_negatives"] += false_negatives
        totals["no_detection_images"] += not detections

    true_positives = totals["true_positives"]
    precision = (
        true_positives / totals["predictions"] if totals["predictions"] else 0.0
    )
    recall = (
        true_positives / totals["ground_truth"] if totals["ground_truth"] else 0.0
    )
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    result: dict[str, int | float] = {
        **totals,
        "iou_threshold": iou_threshold,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Measure class-agnostic bean localization on a YOLO dataset."
    )
    parser.add_argument(
        "--dataset-root",
        type=Path,
        required=True,
        help="Directory containing train, valid, or test image/label folders.",
    )
    parser.add_argument(
        "--split",
        choices=("train", "valid", "test"),
        default="test",
        help="Dataset split to evaluate (default: test).",
    )
    parser.add_argument(
        "--iou-threshold",
        type=float,
        default=0.5,
        help="Minimum IoU for a correct localization (default: 0.5).",
    )
    args = parser.parse_args()
    metrics = evaluate_split(args.dataset_root, args.split, args.iou_threshold)

    print(f"Split: {args.split}")
    print(f"IoU threshold: {metrics['iou_threshold']:.2f} (class-agnostic)")
    print(
        f"Images: {metrics['images']} | "
        f"Ground-truth beans: {metrics['ground_truth']} | "
        f"Predictions: {metrics['predictions']}"
    )
    print(
        f"TP: {metrics['true_positives']} | "
        f"FP: {metrics['false_positives']} | "
        f"FN: {metrics['false_negatives']} | "
        f"Images with no detections: {metrics['no_detection_images']}"
    )
    print(
        f"Precision: {metrics['precision']:.2%} | "
        f"Recall: {metrics['recall']:.2%} | "
        f"F1: {metrics['f1']:.2%}"
    )


if __name__ == "__main__":
    main()
