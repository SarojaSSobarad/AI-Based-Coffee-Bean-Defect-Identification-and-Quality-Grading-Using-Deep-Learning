import os
import shutil
import random
import hashlib
import re

# ============================================================
# SETTINGS
# ============================================================

SOURCE = r"C:\coffeebean_MP\Coffee Bean Defect Detection.v2i.folder"

OUTPUT = r"C:\coffeebean_MP\coffee_dataset_clean"

TRAIN_RATIO = 0.80
VALID_RATIO = 0.10
TEST_RATIO = 0.10

SEED = 42

IMAGE_EXTENSIONS = (
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".webp"
)

random.seed(SEED)


# ============================================================
# FUNCTION: IMAGE HASH
# ============================================================

def get_hash(filepath):

    hasher = hashlib.md5()

    try:
        with open(filepath, "rb") as f:

            while True:

                data = f.read(1024 * 1024)

                if not data:
                    break

                hasher.update(data)

        return hasher.hexdigest()

    except Exception:

        return None


# ============================================================
# FUNCTION: FIND ORIGINAL GROUP
# ============================================================

def get_group_name(filename):

    name = os.path.basename(filename)

    # --------------------------------------------------------
    # Roboflow-style filename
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
    # Normal image
    #
    # Example:
    # longberry_longberry_0.jpg
    # --------------------------------------------------------

    return os.path.splitext(name)[0]


# ============================================================
# CREATE OUTPUT DIRECTORIES
# ============================================================

print("=" * 70)
print("CREATING LEAKAGE-FREE GROUP-BASED DATASET")
print("=" * 70)

for split in ["train", "valid", "test"]:

    os.makedirs(
        os.path.join(OUTPUT, split),
        exist_ok=True
    )


# ============================================================
# COLLECT ALL IMAGES
# ============================================================

print("\nSearching for images...")

all_images = []

for root, dirs, files in os.walk(SOURCE):

    for filename in files:

        if not filename.lower().endswith(IMAGE_EXTENSIONS):
            continue

        filepath = os.path.join(root, filename)

        # ----------------------------------------------------
        # Determine class
        #
        # Expected:
        # dataset/train/Full Black/image.jpg
        # ----------------------------------------------------

        relative = os.path.relpath(
            filepath,
            SOURCE
        )

        parts = relative.split(os.sep)

        if len(parts) < 3:
            continue

        split_name = parts[0]

        if split_name not in ["train", "valid", "test"]:
            continue

        class_name = parts[1]

        group_name = get_group_name(filename)

        all_images.append({
            "path": filepath,
            "class": class_name,
            "group": group_name,
            "filename": filename
        })


print(f"Total images found: {len(all_images)}")


# ============================================================
# REMOVE EXACT DUPLICATES AUTOMATICALLY
# ============================================================

print("\nChecking exact duplicates...")

hashes = {}

unique_images = []

duplicate_count = 0

for i, item in enumerate(all_images):

    file_hash = get_hash(item["path"])

    if file_hash is None:
        continue

    if file_hash in hashes:

        duplicate_count += 1

        continue

    hashes[file_hash] = item["path"]

    unique_images.append(item)

    if (i + 1) % 500 == 0:

        print(
            f"Processed {i + 1}/{len(all_images)}"
        )


print("\nExact duplicates removed automatically:", duplicate_count)

print(
    "Unique images remaining:",
    len(unique_images)
)


# ============================================================
# GROUP IMAGES BY CLASS + ORIGINAL GROUP
# ============================================================

groups = {}

for item in unique_images:

    key = (
        item["class"],
        item["group"]
    )

    if key not in groups:

        groups[key] = []

    groups[key].append(item)


# ============================================================
# GET CLASS NAMES
# ============================================================

classes = sorted(
    set(item["class"] for item in unique_images)
)

print("\nClasses found:")

for cls in classes:

    print(" -", cls)


# ============================================================
# SPLIT EACH CLASS BY GROUP
# ============================================================

final_split = {
    "train": [],
    "valid": [],
    "test": []
}


for class_name in classes:

    print("\n" + "=" * 70)

    print("CLASS:", class_name)

    # --------------------------------------------------------
    # Get all groups belonging to this class
    # --------------------------------------------------------

    class_groups = []

    for (cls, group_name), images in groups.items():

        if cls == class_name:

            class_groups.append(
                (group_name, images)
            )

    # --------------------------------------------------------
    # Shuffle groups
    # --------------------------------------------------------

    random.shuffle(class_groups)

    total_images = sum(
        len(images)
        for _, images in class_groups
    )

    target_train = round(
        total_images * TRAIN_RATIO
    )

    target_valid = round(
        total_images * VALID_RATIO
    )

    train_count = 0
    valid_count = 0
    test_count = 0

    train_groups = []
    valid_groups = []
    test_groups = []

    # --------------------------------------------------------
    # Assign WHOLE groups
    # --------------------------------------------------------

    for group_name, images in class_groups:

        group_size = len(images)

        # TRAIN
        if train_count < target_train:

            train_groups.append(
                (group_name, images)
            )

            train_count += group_size

        # VALID
        elif valid_count < target_valid:

            valid_groups.append(
                (group_name, images)
            )

            valid_count += group_size

        # TEST
        else:

            test_groups.append(
                (group_name, images)
            )

            test_count += group_size


    # --------------------------------------------------------
    # Add to final split
    # --------------------------------------------------------

    for group_name, images in train_groups:

        final_split["train"].extend(images)

    for group_name, images in valid_groups:

        final_split["valid"].extend(images)

    for group_name, images in test_groups:

        final_split["test"].extend(images)


    print("Total :", total_images)

    print(
        "Train :",
        train_count
    )

    print(
        "Valid :",
        valid_count
    )

    print(
        "Test  :",
        test_count
    )


# ============================================================
# COPY FILES
# ============================================================

print("\n")
print("=" * 70)
print("COPYING FILES")
print("=" * 70)


for split in ["train", "valid", "test"]:

    print("\nProcessing:", split)

    for item in final_split[split]:

        class_name = item["class"]

        destination_folder = os.path.join(
            OUTPUT,
            split,
            class_name
        )

        os.makedirs(
            destination_folder,
            exist_ok=True
        )

        source_file = item["path"]

        destination_file = os.path.join(
            destination_folder,
            item["filename"]
        )

        shutil.copy2(
            source_file,
            destination_file
        )


# ============================================================
# FINAL RESULTS
# ============================================================

print("\n")
print("=" * 70)
print("FINAL DATASET SPLIT")
print("=" * 70)

total = 0

for split in ["train", "valid", "test"]:

    count = len(final_split[split])

    percentage = (
        count / len(unique_images)
    ) * 100

    print(
        f"{split.upper():6} : "
        f"{count:5} images "
        f"({percentage:.2f}%)"
    )

    total += count


print("-" * 70)

print(
    f"TOTAL  : {total:5} images"
)

print("\nDataset created at:")

print(OUTPUT)

print("\n")
print("=" * 70)
print("DONE")
print("=" * 70)