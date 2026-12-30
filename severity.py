"""Image-based defect statistics for the seven-class coffee bean model."""

from collections import Counter
from collections.abc import Iterable
from typing import TypedDict


CLASS_NAMES = (
    "Full Black",
    "Full Sour",
    "Healthy",
    "Partial Black",
    "Partial Sour",
    "Severe Insect Damage",
    "Slight Insect Damage",
)

DISCLAIMER = (
    "Image-based estimates from detected beans; detection may miss beans. "
    "Not an official SCA 350 g physical assessment."
)


class SeverityReport(TypedDict):
    total_beans: int
    healthy_beans: int
    defective_beans: int
    defect_prevalence_percent: float
    class_counts: dict[str, int]
    category_1_equivalents: int
    category_1_per_100_beans: float
    category_2_equivalents: int
    category_2_per_100_beans: float
    total_equivalents: int
    equivalent_rate_per_100_beans: float
    grade: str
    quality: str
    grading_note: str
    disclaimer: str


def calculate_image_severity(predicted_classes: Iterable[str]) -> SeverityReport:
    """Calculate image-based defect totals from one class per detected bean.

    Full defect equivalents are floored independently for each defect class.
    For multiple beans, project grades use total equivalents per 100 detected
    beans: A at 5 or fewer, B above 5 through 10, and C above 10. A single
    bean uses its class category directly.
    """
    if isinstance(predicted_classes, str):
        raise TypeError("predicted_classes must be an iterable of class names.")

    try:
        classes = tuple(predicted_classes)
    except TypeError as error:
        raise TypeError(
            "predicted_classes must be an iterable of class names."
        ) from error

    if not classes:
        raise ValueError("At least one detected bean is required.")
    if any(not isinstance(class_name, str) for class_name in classes):
        raise TypeError("Every predicted class must be a string.")

    unknown_classes = set(classes).difference(CLASS_NAMES)
    if unknown_classes:
        unknown = ", ".join(sorted(unknown_classes))
        raise ValueError(f"Unknown coffee bean class name(s): {unknown}")

    raw_counts = Counter(classes)
    class_counts = {
        class_name: raw_counts.get(class_name, 0)
        for class_name in CLASS_NAMES
    }

    total_beans = len(classes)
    healthy_beans = class_counts["Healthy"]
    defective_beans = total_beans - healthy_beans
    category_1 = (
        class_counts["Full Black"]
        + class_counts["Full Sour"]
        + class_counts["Severe Insect Damage"] // 5
    )
    category_2 = (
        class_counts["Partial Black"] // 3
        + class_counts["Partial Sour"] // 3
        + class_counts["Slight Insect Damage"] // 10
    )
    total_equivalents = category_1 + category_2
    category_1_per_100_beans = category_1 * 100 / total_beans
    category_2_per_100_beans = category_2 * 100 / total_beans
    equivalent_rate_per_100_beans = total_equivalents * 100 / total_beans

    if total_beans == 1:
        if healthy_beans:
            grade, quality = "A", "High Quality"
        elif (
            class_counts["Full Black"]
            or class_counts["Full Sour"]
            or class_counts["Severe Insect Damage"]
        ):
            grade, quality = "C", "Low Quality"
        else:
            grade, quality = "B", "Moderate Quality"
        grading_note = (
            "Single-bean rule applied: Healthy is A, Category 2 defect is B, "
            "and Category 1 defect is C."
        )
    elif equivalent_rate_per_100_beans <= 5:
        grade, quality = "A", "High Quality"
        grading_note = (
            f"{equivalent_rate_per_100_beans:.2f} defect equivalent(s) per "
            "100 beans is at or below 5."
        )
    elif equivalent_rate_per_100_beans <= 10:
        grade, quality = "B", "Moderate Quality"
        grading_note = (
            f"{equivalent_rate_per_100_beans:.2f} defect equivalent(s) per "
            "100 beans is above 5 and at or below 10."
        )
    else:
        grade, quality = "C", "Low Quality"
        grading_note = (
            f"{equivalent_rate_per_100_beans:.2f} defect equivalent(s) per "
            "100 beans is above 10."
        )

    return {
        "total_beans": total_beans,
        "healthy_beans": healthy_beans,
        "defective_beans": defective_beans,
        "defect_prevalence_percent": round(
            defective_beans / total_beans * 100, 2
        ),
        "class_counts": class_counts,
        "category_1_equivalents": category_1,
        "category_1_per_100_beans": round(category_1_per_100_beans, 2),
        "category_2_equivalents": category_2,
        "category_2_per_100_beans": round(category_2_per_100_beans, 2),
        "total_equivalents": total_equivalents,
        "equivalent_rate_per_100_beans": round(
            equivalent_rate_per_100_beans, 2
        ),
        "grade": grade,
        "quality": quality,
        "grading_note": grading_note,
        "disclaimer": DISCLAIMER,
    }
