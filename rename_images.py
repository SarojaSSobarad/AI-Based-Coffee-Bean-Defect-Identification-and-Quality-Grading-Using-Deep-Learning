import os

# ============================================================
# PATH TO DATASET
# ============================================================

DATASET_PATH = r"C:\coffeebean_MP\Coffee Bean Defect Detection.v2i.folder"

# These are the actual dataset splits
SPLITS = ["train", "valid", "test"]

# Supported image extensions
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")

print("=" * 60)
print("RENAMING IMAGES INSIDE EACH CLASS FOLDER")
print("=" * 60)

total_renamed = 0

for split in SPLITS:

    split_path = os.path.join(DATASET_PATH, split)

    if not os.path.exists(split_path):
        print(f"\nWARNING: {split} folder not found!")
        continue

    print(f"\n{'=' * 60}")
    print(f"SPLIT: {split.upper()}")
    print(f"{'=' * 60}")

    # Get class folders
    class_folders = [
        folder for folder in os.listdir(split_path)
        if os.path.isdir(os.path.join(split_path, folder))
    ]

    for class_name in sorted(class_folders):

        class_path = os.path.join(split_path, class_name)

        images = [
            file for file in os.listdir(class_path)
            if file.lower().endswith(IMAGE_EXTENSIONS)
        ]

        images.sort()

        print(f"\nClass: {class_name}")
        print(f"Images found: {len(images)}")

        if not images:
            continue

        # ----------------------------------------------------
        # STEP 1: Temporarily rename all images
        # This prevents filename conflicts
        # ----------------------------------------------------

        temp_files = []

        for i, old_name in enumerate(images, start=1):

            old_path = os.path.join(class_path, old_name)

            extension = os.path.splitext(old_name)[1].lower()

            temp_name = f"temp_rename_{i}{extension}"
            temp_path = os.path.join(class_path, temp_name)

            os.rename(old_path, temp_path)

            temp_files.append((temp_name, extension))

        # ----------------------------------------------------
        # STEP 2: Rename to 1.jpg, 2.jpg, 3.jpg...
        # ----------------------------------------------------

        for i, (temp_name, extension) in enumerate(temp_files, start=1):

            temp_path = os.path.join(class_path, temp_name)

            new_name = f"{i}{extension}"
            new_path = os.path.join(class_path, new_name)

            os.rename(temp_path, new_path)

        print(f"Renamed: {len(images)} images")

        total_renamed += len(images)

print("\n" + "=" * 60)
print("RENAMING COMPLETED")
print("=" * 60)
print(f"Total images renamed: {total_renamed}")
print("=" * 60)