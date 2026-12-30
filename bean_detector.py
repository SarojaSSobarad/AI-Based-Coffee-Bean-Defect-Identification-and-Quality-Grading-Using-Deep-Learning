"""YOLOE-based coffee bean localization."""

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


PROJECT_DIR = Path(__file__).resolve().parent
WEIGHTS_PATH = PROJECT_DIR / "yoloe-26s-seg.pt"
PROMPT = ["coffee bean"]
CONFIDENCE = 0.001
IMAGE_SIZE = 960
MAX_DETECTIONS = 300

_detector = None


@dataclass(frozen=True)
class BeanDetection:
    x1: int
    y1: int
    x2: int
    y2: int
    confidence: float


def get_detector():
    global _detector

    if _detector is None:
        if not WEIGHTS_PATH.is_file():
            raise FileNotFoundError(f"YOLOE weights not found: {WEIGHTS_PATH}")

        from ultralytics import YOLOE

        detector = YOLOE(str(WEIGHTS_PATH))
        detector.set_classes(PROMPT)
        _detector = detector

    return _detector


def _mask_box(mask_points, fallback_box, image_width, image_height):
    x1, y1, x2, y2 = fallback_box
    if mask_points is not None and len(mask_points) >= 3:
        points = np.asarray(mask_points, dtype=np.float32)
        if points.ndim == 2 and points.shape[1] == 2 and np.isfinite(points).all():
            mask_x1, mask_y1 = points.min(axis=0)
            mask_x2, mask_y2 = points.max(axis=0)
            box_area = max(0.0, x2 - x1) * max(0.0, y2 - y1)
            mask_area = max(0.0, mask_x2 - mask_x1) * max(
                0.0, mask_y2 - mask_y1
            )
            area_ratio = mask_area / box_area if box_area else 0.0
            if 0.35 <= area_ratio <= 1.05:
                pad = max(2, int(min(mask_x2 - mask_x1, mask_y2 - mask_y1) * 0.03))
                x1, y1 = mask_x1 - pad, mask_y1 - pad
                x2, y2 = mask_x2 + pad, mask_y2 + pad

    return (
        max(0, min(image_width, int(np.floor(x1)))),
        max(0, min(image_height, int(np.floor(y1)))),
        max(0, min(image_width, int(np.ceil(x2)))),
        max(0, min(image_height, int(np.ceil(y2)))),
    )


def _split_mask_boxes(mask_points, fallback_box, image_bgr):
    image_height, image_width = image_bgr.shape[:2]
    fallback = _mask_box(
        mask_points,
        fallback_box,
        image_width,
        image_height,
    )
    if mask_points is None or len(mask_points) < 3:
        return [fallback]

    points = np.asarray(mask_points, dtype=np.float32)
    if points.ndim != 2 or points.shape[1] != 2 or not np.isfinite(points).all():
        return [fallback]

    polygon = np.rint(points).astype(np.int32)
    x, y, width, height = cv2.boundingRect(polygon)
    x1 = max(0, x)
    y1 = max(0, y)
    x2 = min(image_width, x + width)
    y2 = min(image_height, y + height)
    if x1 >= x2 or y1 >= y2:
        return [fallback]

    local_polygon = polygon - np.array([x1, y1], dtype=np.int32)
    mask = np.zeros((y2 - y1, x2 - x1), dtype=np.uint8)
    cv2.fillPoly(mask, [local_polygon], 1)
    distance = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    maximum_distance = float(distance.max())
    if maximum_distance < 3:
        return [fallback]

    peak_kernel_size = max(3, int(maximum_distance * 0.6) | 1)
    peak_kernel = np.ones(
        (peak_kernel_size, peak_kernel_size),
        dtype=np.uint8,
    )
    local_maxima = (
        (distance >= cv2.dilate(distance, peak_kernel) - 1e-5)
        & (distance >= maximum_distance * 0.65)
    )
    peak_count, peak_labels, _, peak_centers = (
        cv2.connectedComponentsWithStats(local_maxima.astype(np.uint8), 8)
    )

    candidates = []
    for label in range(1, peak_count):
        center_x, center_y = peak_centers[label]
        peak_value = distance[
            int(round(center_y)),
            int(round(center_x)),
        ]
        candidates.append(
            (float(peak_value), label, (float(center_x), float(center_y)))
        )

    min_peak_distance = max(15.0, maximum_distance * 0.8)
    peaks = []
    for candidate in sorted(candidates, reverse=True):
        center = candidate[2]
        if all(
            np.hypot(center[0] - existing[2][0], center[1] - existing[2][1])
            >= min_peak_distance
            for existing in peaks
        ):
            peaks.append(candidate)

    if len(peaks) < 2:
        return [fallback]

    markers = np.zeros(mask.shape, dtype=np.int32)
    markers[mask == 0] = 1
    for marker, (_, peak_label, _) in enumerate(peaks, start=2):
        markers[peak_labels == peak_label] = marker

    cv2.watershed(image_bgr[y1:y2, x1:x2].copy(), markers)

    mask_area = int(np.count_nonzero(mask))
    split_boxes = []
    for marker in range(2, len(peaks) + 2):
        region_y, region_x = np.where((markers == marker) & (mask > 0))
        if not len(region_x) or len(region_x) < mask_area * 0.2:
            return [fallback]

        region_x1 = int(region_x.min())
        region_x2 = int(region_x.max()) + 1
        region_y1 = int(region_y.min())
        region_y2 = int(region_y.max()) + 1
        padding = max(
            2,
            int(min(region_x2 - region_x1, region_y2 - region_y1) * 0.02),
        )
        split_boxes.append(
            (
                max(0, x1 + region_x1 - padding),
                max(0, y1 + region_y1 - padding),
                min(image_width, x1 + region_x2 + padding),
                min(image_height, y1 + region_y2 + padding),
            )
        )

    return split_boxes if len(split_boxes) >= 2 else [fallback]


def suppress_duplicate_detections(
    detections: list[BeanDetection],
    iou_threshold: float = 0.35,
    containment_threshold: float = 0.8,
) -> list[BeanDetection]:
    """Remove overlapping or nested boxes that refer to the same bean."""
    ranked = sorted(detections, key=lambda bean: bean.confidence, reverse=True)
    kept: list[BeanDetection] = []

    for candidate in ranked:
        candidate_area = (candidate.x2 - candidate.x1) * (
            candidate.y2 - candidate.y1
        )
        remove_indices: list[int] = []
        is_duplicate = False

        for index, existing in enumerate(kept):
            existing_area = (existing.x2 - existing.x1) * (
                existing.y2 - existing.y1
            )
            intersection_width = max(
                0,
                min(candidate.x2, existing.x2) - max(candidate.x1, existing.x1),
            )
            intersection_height = max(
                0,
                min(candidate.y2, existing.y2) - max(candidate.y1, existing.y1),
            )
            intersection = intersection_width * intersection_height
            union = candidate_area + existing_area - intersection
            iou = intersection / union if union else 0.0
            smaller_area = min(candidate_area, existing_area)
            containment = intersection / smaller_area if smaller_area else 0.0

            if containment >= containment_threshold and candidate_area != existing_area:
                if candidate_area < existing_area:
                    is_duplicate = True
                    break
                remove_indices.append(index)
            elif iou > iou_threshold:
                is_duplicate = True
                break

        if not is_duplicate:
            for index in reversed(remove_indices):
                kept.pop(index)
            kept.append(candidate)

    return kept


def detect_beans(image_bgr: np.ndarray) -> list[BeanDetection]:
    """Detect coffee bean candidates and return boxes in reading order."""
    if (
        not isinstance(image_bgr, np.ndarray)
        or image_bgr.ndim != 3
        or image_bgr.shape[2] != 3
        or image_bgr.size == 0
    ):
        raise ValueError("Expected a non-empty BGR image with three channels.")

    image_height, image_width = image_bgr.shape[:2]
    result = get_detector().predict(
        source=image_bgr,
        conf=CONFIDENCE,
        imgsz=IMAGE_SIZE,
        device="cpu",
        max_det=MAX_DETECTIONS,
        verbose=False,
    )[0]

    if result.boxes is None or len(result.boxes) == 0:
        return []

    raw_boxes = result.boxes.xyxy.cpu().numpy()
    scores = result.boxes.conf.cpu().numpy()
    masks = result.masks.xy if result.masks is not None else []
    min_dimension = max(8, int(min(image_height, image_width) * 0.012))
    raw_areas = [
        max(0.0, box[2] - box[0]) * max(0.0, box[3] - box[1])
        for box in raw_boxes
    ]
    median_area = float(np.median(raw_areas)) if raw_areas else 0.0
    detections = []

    for index, (raw_box, score) in enumerate(zip(raw_boxes, scores)):
        mask_points = masks[index] if index < len(masks) else None
        raw_width = max(0.0, raw_box[2] - raw_box[0])
        raw_height = max(0.0, raw_box[3] - raw_box[1])
        raw_aspect_ratio = raw_width / raw_height if raw_height else 0.0
        raw_area = raw_width * raw_height
        may_contain_multiple_beans = (
            median_area > 0
            and raw_area >= median_area * 1.35
        ) or raw_aspect_ratio >= 1.6 or (
            raw_aspect_ratio > 0 and raw_aspect_ratio <= 0.625
        )

        if may_contain_multiple_beans:
            candidate_boxes = _split_mask_boxes(
                mask_points,
                raw_box,
                image_bgr,
            )
        else:
            candidate_boxes = [
                _mask_box(
                    mask_points,
                    raw_box,
                    image_width,
                    image_height,
                )
            ]

        for x1, y1, x2, y2 in candidate_boxes:
            box_width = x2 - x1
            box_height = y2 - y1
            if box_width < min_dimension or box_height < min_dimension:
                continue

            aspect_ratio = box_width / box_height
            if not 0.2 <= aspect_ratio <= 5.0:
                continue

            detections.append(
                BeanDetection(
                    x1=x1,
                    y1=y1,
                    x2=x2,
                    y2=y2,
                    confidence=float(score),
                )
            )

    detections = suppress_duplicate_detections(detections)
    row_height = max(30, int(image_height * 0.12))
    detections.sort(key=lambda bean: (bean.y1 // row_height, bean.x1))
    return detections
