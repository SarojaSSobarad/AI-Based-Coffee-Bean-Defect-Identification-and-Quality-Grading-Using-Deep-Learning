# =============================================================
# CoffeeVision AI — Professional Image Annotator
#
# Draws:
#   • Tight bounding boxes around each detected coffee bean
#   • Corner-bracket style (more professional than full rectangle)
#   • Color-coded by severity:
#       GREEN  = Healthy
#       YELLOW = Mild defect
#       RED    = Severe defect
#   • Label: #01 Healthy 97%  placed close to the bean
#   • Alpha-blended pill-shaped label background for readability
# =============================================================

import cv2
import numpy as np
import os
import base64
from config import DEFECT_SEVERITY, BOX_COLORS


# ─────────────────────────────────────────────
# Color helpers
# ─────────────────────────────────────────────

def get_box_color(class_name):
    """Return BGR color for 3-tier severity system."""
    tier = DEFECT_SEVERITY.get(class_name, "mild")
    return BOX_COLORS.get(tier, BOX_COLORS["mild"])


# ─────────────────────────────────────────────
# Drawing primitives
# ─────────────────────────────────────────────

def draw_corner_brackets(img, x1, y1, x2, y2, color, thickness=2, bracket_len_ratio=0.25):
    """
    Draw professional corner-bracket style bounding box.
    Only the four corners are drawn, not the full rectangle edges.
    """
    bw = x2 - x1
    bh = y2 - y1
    bl = max(8, int(min(bw, bh) * bracket_len_ratio))

    pts = [
        # Top-left
        ((x1, y1 + bl), (x1, y1), (x1 + bl, y1)),
        # Top-right
        ((x2 - bl, y1), (x2, y1), (x2, y1 + bl)),
        # Bottom-left
        ((x1, y2 - bl), (x1, y2), (x1 + bl, y2)),
        # Bottom-right
        ((x2 - bl, y2), (x2, y2), (x2, y2 - bl)),
    ]

    for p0, p1, p2 in pts:
        cv2.line(img, p0, p1, color, thickness, cv2.LINE_AA)
        cv2.line(img, p1, p2, color, thickness, cv2.LINE_AA)


def draw_full_rect(img, x1, y1, x2, y2, color, thickness=2):
    """Draw a standard rectangle (used when box is very small)."""
    cv2.rectangle(img, (x1, y1), (x2, y2), color, thickness)


def draw_label(img, text, anchor_x, anchor_y, color, font_scale, font_thickness, 
               position="above", img_h=None, img_w=None):
    """
    Draw a pill-shaped label with alpha-blended background.

    Args:
        img      : image to draw on (modified in place)
        text     : label string
        anchor_x : left x of the bounding box
        anchor_y : y1 or y2 depending on position
        color    : BGR color of the box/label background
        font_scale: OpenCV font scale
        font_thickness: text thickness
        position : 'above' or 'below'
        img_h, img_w: image dimensions for clamping
    """
    font = cv2.FONT_HERSHEY_SIMPLEX
    (tw, th), baseline = cv2.getTextSize(text, font, font_scale, font_thickness)

    pad_x, pad_y = 6, 4
    label_w = tw + pad_x * 2
    label_h = th + pad_y * 2 + baseline

    if position == "above":
        lx1 = anchor_x
        ly1 = anchor_y - label_h - 2
        ly2 = anchor_y - 2
    else:  # below
        lx1 = anchor_x
        ly1 = anchor_y + 2
        ly2 = anchor_y + label_h + 2

    lx2 = lx1 + label_w

    # Clamp to image bounds
    if img_w and lx2 > img_w:
        shift = lx2 - img_w
        lx1 = max(0, lx1 - shift)
        lx2 = min(img_w, lx1 + label_w)
    if img_h and ly1 < 0:
        ly1 = 0
        ly2 = label_h
    if img_h and ly2 > img_h:
        ly2 = img_h
        ly1 = max(0, ly2 - label_h)

    # Create overlay for alpha blending
    overlay = img.copy()
    # Darker tint of the box color for background
    bg_color = tuple(max(0, int(c * 0.55)) for c in color)
    cv2.rectangle(overlay, (lx1, ly1), (lx2, ly2), bg_color, -1)
    # Rounded-ish look: draw two small circles at the ends of the pill
    r = (ly2 - ly1) // 2
    if r > 0:
        cv2.circle(overlay, (lx1 + r, (ly1 + ly2) // 2), r, bg_color, -1)
        cv2.circle(overlay, (lx2 - r, (ly1 + ly2) // 2), r, bg_color, -1)

    # Alpha blend: 80% opaque
    cv2.addWeighted(overlay, 0.82, img, 0.18, 0, img)

    # Draw thin colored border around label
    cv2.rectangle(img, (lx1, ly1), (lx2, ly2), color, 1, cv2.LINE_AA)

    # White text
    text_x = lx1 + pad_x
    text_y = ly2 - pad_y - baseline
    cv2.putText(img, text, (text_x, text_y), font, font_scale,
                (255, 255, 255), font_thickness, cv2.LINE_AA)


# ─────────────────────────────────────────────
# Main annotation function
# ─────────────────────────────────────────────

def draw_annotations(image_bgr, bean_results):
    """
    Draw professional bounding boxes and labels on the group image.

    Args:
        image_bgr   : numpy array, original BGR image
        bean_results: list of dicts with bean detection + classification info

    Returns:
        annotated_bgr: numpy array with drawn annotations
    """
    if not bean_results:
        return image_bgr.copy()

    annotated = image_bgr.copy()
    h, w = annotated.shape[:2]

    # ── Scale parameters to image size ──
    # Reference: a 1000-px image uses font_scale=0.48, thickness=1, box_thick=2
    ref_dim = min(h, w)
    scale_factor = ref_dim / 600.0
    font_scale   = max(0.35, min(0.75, 0.48 * scale_factor))
    font_thick   = max(1, int(1.0 * scale_factor))
    box_thick    = max(2, int(2.5 * scale_factor))
    bracket_pct  = 0.30  # corner bracket = 30% of box side

    for bean in bean_results:
        x1 = int(bean["x1"])
        y1 = int(bean["y1"])
        x2 = int(bean["x2"])
        y2 = int(bean["y2"])
        cls    = bean.get("class_name", "Unknown")
        cls_conf = bean.get("classification_confidence", 0)
        bean_id  = bean.get("bean_id", 0)

        color = get_box_color(cls)

        bw = x2 - x1
        bh = y2 - y1

        # ── Draw bounding box ──
        if bw > 30 and bh > 30:
            draw_corner_brackets(annotated, x1, y1, x2, y2, color,
                                 thickness=box_thick, bracket_len_ratio=bracket_pct)
        else:
            draw_full_rect(annotated, x1, y1, x2, y2, color, thickness=max(1, box_thick))

        # ── Build label: "#01 Healthy 97%" ──
        label = f"#{bean_id:02d} {cls} {cls_conf:.0f}%"

        # Determine best label position (above is preferred)
        font = cv2.FONT_HERSHEY_SIMPLEX
        (_, lh), _ = cv2.getTextSize(label, font, font_scale, font_thick)
        label_height_needed = lh + 14  # padding

        if y1 >= label_height_needed + 2:
            pos = "above"
            anchor_y = y1
        elif y2 + label_height_needed + 2 <= h:
            pos = "below"
            anchor_y = y2
        else:
            # Last resort: draw inside the box at the top
            pos = "below"
            anchor_y = max(0, y1 - 2)

        draw_label(
            annotated, label,
            anchor_x=x1,
            anchor_y=anchor_y,
            color=color,
            font_scale=font_scale,
            font_thickness=font_thick,
            position=pos,
            img_h=h,
            img_w=w,
        )

    return annotated


# ─────────────────────────────────────────────
# Save & encode helpers
# ─────────────────────────────────────────────

def save_annotated_image(image_bgr, bean_results, output_path):
    """
    Draw annotations and save the annotated image.

    Args:
        image_bgr   : original image (numpy BGR)
        bean_results: per-bean results list
        output_path : file path to save the annotated image

    Returns:
        output_path if saved, None if failed
    """
    try:
        annotated = draw_annotations(image_bgr, bean_results)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        cv2.imwrite(output_path, annotated)
        return output_path
    except Exception as e:
        print(f"[Annotator] Error saving annotated image: {e}")
        return None


def image_to_base64(image_bgr):
    """
    Convert a BGR image to base64-encoded JPEG string for inline display.
    """
    _, buffer = cv2.imencode(".jpg", image_bgr, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return base64.b64encode(buffer).decode("utf-8")
