import os
import re
from collections import defaultdict

# ============================================================
# DATASET PATH
# ============================================================

DATASET_PATH = r"C:\coffeebean_MP\coffee_dataset_clean"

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

    name = os.path.basename(filename)

    # --------------------------------------------------------
    # Roboflow format
    #
    # Example:
    # Full-Black_01_jpg.rf.abc123.jpg
    #
    # Group:
    # Full-Black_01
    # --------------------------------------------------------

    match = re.match(
        r"(.+?)_jpg\.rf\.[a-fA-F0-9]+",
        name,
        re.IGNORECASE
    )

    if match:
        return match.group(1)

    # --------------------------------------------------------
    # If no Roboflow pattern is found
    # --------------------------------------------------------

    return os.path.splitext(name)[0]


# ============================================================
# START
# ============================================================

print("=" * 70)
print("CHECKING TRAIN / VALID / TEST GROUP LEAKAGE")
print("=" * 70)

print("\nDataset:")
print(DATASET_PATH)


# ============================================================
# STORE GROUP INFORMATION
# ============================================================

group_locations = defaultdict(
    lambda: defaultdict(list)
)

total_images = 0


# ============================================================
# SCAN DATASET
# ============================================================

for split in SPLITS:

    split_path = os.path.join(
        DATASET_PATH,
        split
    )

    if not os.path.exists(split_path):

        print(
            f"\nWARNING: {split} folder not found!"
        )

        continue

    # --------------------------------------------------------
    # Find class folders
    # --------------------------------------------------------

    class_folders = [
        folder
        for folder in os.listdir(split_path)
        if os.path.isdir(
            os.path.join(split_path, folder)
        )
    ]

    for class_name in sorted(class_folders):

        class_path = os.path.join(
            split_path,
            class_name
        )

        for filename in os.listdir(class_path):

            if not filename.lower().endswith(
                IMAGE_EXTENSIONS
            ):
                continue

            total_images += 1

            group_name = get_group_name(
                filename
            )

            # Keep class as part of the key
            group_key = (
                class_name,
                group_name
            )

            group_locations[group_key][
                split
            ].append(filename)


# ============================================================
# FIND CROSS-SPLIT GROUPS
# ============================================================

cross_split_groups = []

for group_key, split_data in group_locations.items():

    splits_found = list(split_data.keys())

    if len(splits_found) > 1:

        cross_split_groups.append(
            (
                group_key,
                split_data
            )
        )


# ============================================================
# RESULTS
# ============================================================

print("\n")
print("=" * 70)
print("RESULT")
print("=" * 70)

print(
    f"Total images checked       : {total_images}"
)

print(
    f"Total unique groups checked: "
    f"{len(group_locations)}"
)

print(
    f"Cross-split groups found   : "
    f"{len(cross_split_groups)}"
)


# ============================================================
# SHOW LEAKAGE
# ============================================================

if len(cross_split_groups) == 0:

    print("\n")
    print("=" * 70)
    print("STATUS: PASSED")
    print("=" * 70)

    print(
        "\nNo cross-split groups were found."
    )

    print(
        "Train / Valid / Test group leakage = 0"
    )

    print(
        "\nYour dataset is ready for augmentation."
    )

else:

    print("\n")
    print("=" * 70)
    print("STATUS: ATTENTION REQUIRED")
    print("=" * 70)

    print(
        f"\n{len(cross_split_groups)} "
        f"groups occur in multiple splits."
    )

    print(
        "\nShowing first 20 groups:\n"
    )

    for index, (group_key, split_data) in enumerate(
        cross_split_groups[:20],
        start=1
    ):

        class_name, group_name = group_key

        print(
            f"{index}. "
            f"Class: {class_name}"
        )

        print(
            f"   Original group: {group_name}"
        )

        for split in ["train", "valid", "test"]:

            if split in split_data:

                files = split_data[split]

                print(
                    f"   {split}: "
                    f"{len(files)} image(s)"
                )

                for filename in files[:3]:

                    print(
                        f"      - {filename}"
                    )

                if len(files) > 3:

                    print(
                        f"      ... and "
                        f"{len(files) - 3} more"
                    )

        print()


# ============================================================
# SPLIT COUNTS
# ============================================================

print("=" * 70)
print("SPLIT IMAGE COUNTS")
print("=" * 70)

for split in SPLITS:

    count = 0

    split_path = os.path.join(
        DATASET_PATH,
        split
    )

    if os.path.exists(split_path):

        for root, dirs, files in os.walk(
            split_path
        ):

            for filename in files:

                if filename.lower().endswith(
                    IMAGE_EXTENSIONS
                ):
                    count += 1

    percentage = (
        count / total_images * 100
        if total_images > 0
        else 0
    )

    print(
        f"{split.upper():6} : "
        f"{count:5} images "
        f"({percentage:.2f}%)"
    )


# ============================================================
# FINAL MESSAGE
# ============================================================

print("\n")
print("=" * 70)
print("CHECK COMPLETED")
print("=" * 70)