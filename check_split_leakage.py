import os
from collections import defaultdict

# ============================================================
# PATH
# ============================================================

DATASET_PATH = r"C:\coffeebean_MP\coffee_dataset_70_15_15"

SPLITS = ["train", "valid", "test"]

IMAGE_EXTENSIONS = (
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".webp"
)


# ============================================================
# EXTRACT ORIGINAL GROUP
# ============================================================

def get_group_name(filename):
    """
    Example:

    Full-Black_01_jpg.rf.0a7b5ac....jpg
                    ↓
    Full-Black_01

    Healthy images without .rf hashes are treated
    as individual images.
    """

    name = os.path.splitext(filename)[0]

    # Roboflow-style filename
    if "_jpg.rf." in name:
        return name.split("_jpg.rf.")[0]

    # Other common image extensions
    if "_png.rf." in name:
        return name.split("_png.rf.")[0]

    if "_jpeg.rf." in name:
        return name.split("_jpeg.rf.")[0]

    if "_bmp.rf." in name:
        return name.split("_bmp.rf.")[0]

    # No Roboflow hash
    # Treat the complete filename as its own group
    return name


# ============================================================
# COLLECT GROUPS
# ============================================================

groups = defaultdict(lambda: defaultdict(list))

print("\n==============================================")
print("CHECKING TRAIN / VALID / TEST GROUP LEAKAGE")
print("==============================================")

for split in SPLITS:

    split_path = os.path.join(DATASET_PATH, split)

    if not os.path.exists(split_path):
        print(f"\nWARNING: {split_path} not found")
        continue

    for class_name in os.listdir(split_path):

        class_path = os.path.join(split_path, class_name)

        if not os.path.isdir(class_path):
            continue

        for filename in os.listdir(class_path):

            if not filename.lower().endswith(IMAGE_EXTENSIONS):
                continue

            group_name = get_group_name(filename)

            # Include class in key so that identical
            # names in different classes are not mixed
            group_key = f"{class_name}|||{group_name}"

            groups[group_key][split].append(filename)


# ============================================================
# FIND CROSS-SPLIT GROUPS
# ============================================================

leakage_groups = []

for group_key, split_data in groups.items():

    splits_present = [
        split
        for split in SPLITS
        if split in split_data
    ]

    if len(splits_present) > 1:

        leakage_groups.append(
            (group_key, split_data)
        )


# ============================================================
# RESULTS
# ============================================================

print("\n==============================================")
print("RESULT")
print("==============================================")

print(
    f"Total unique groups checked : {len(groups)}"
)

print(
    f"Cross-split groups found    : {len(leakage_groups)}"
)


# ============================================================
# DISPLAY LEAKAGE
# ============================================================

if len(leakage_groups) == 0:

    print("\n✅ NO CROSS-SPLIT GROUP LEAKAGE FOUND.")

else:

    print(
        "\n⚠️ CROSS-SPLIT GROUPS FOUND!"
    )

    print(
        "The following original groups appear "
        "in multiple splits:\n"
    )

    for index, (group_key, split_data) in enumerate(
        leakage_groups[:50],
        start=1
    ):

        class_name, group_name = group_key.split(
            "|||",
            1
        )

        print(
            f"\n{index}. Class: {class_name}"
        )

        print(
            f"   Original group: {group_name}"
        )

        for split in SPLITS:

            if split in split_data:

                print(
                    f"   {split}: "
                    f"{len(split_data[split])} image(s)"
                )

                for filename in split_data[split][:3]:

                    print(
                        f"      - {filename}"
                    )

                if len(split_data[split]) > 3:

                    print(
                        f"      ... and "
                        f"{len(split_data[split]) - 3} more"
                    )


    if len(leakage_groups) > 50:

        print(
            f"\n... showing first 50 of "
            f"{len(leakage_groups)} groups."
        )


# ============================================================
# SUMMARY
# ============================================================

print("\n==============================================")
print("SUMMARY")
print("==============================================")

if len(leakage_groups) == 0:

    print("STATUS: PASS ✅")
    print(
        "Train, validation and test groups "
        "do not overlap."
    )

else:

    print("STATUS: ATTENTION REQUIRED ⚠️")
    print(
        f"{len(leakage_groups)} groups occur "
        "in multiple splits."
    )

print("==============================================")