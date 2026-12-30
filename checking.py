import os
import shutil
import random
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from PIL import Image

# ============================================================
# PATHS
# ============================================================

SOURCE_TRAIN = r"C:\coffeebean_MP\coffee_dataset_clean\train"

OUTPUT_DATASET = r"C:\coffeebean_MP\coffee_dataset_final"

OUTPUT_TRAIN = os.path.join(OUTPUT_DATASET, "train")
OUTPUT_VALID = os.path.join(
    r"C:\coffeebean_MP\coffee_dataset_augmented", "valid"
)
OUTPUT_TEST = os.path.join(
    r"C:\coffeebean_MP\coffee_dataset_augmented", "test"
)

TARGET_IMAGES = 900

CLASSES = [
    "Full Black",
    "Full Sour",
    "Healthy",
    "Partial Black",
    "Partial Sour",
    "Severe Insect Damange",
    "Slight Insect Damage"
]

VALID_EXTENSIONS = (".jpg", ".jpeg", ".png")

random.seed(42)

# ============================================================
# SAFE AUGMENTATION
# ============================================================

datagen = ImageDataGenerator(
    rotation_range=12,
    width_shift_range=0.08,
    height_shift_range=0.08,
    zoom_range=0.10,
    shear_range=0.05,
    horizontal_flip=True,
    brightness_range=(0.90, 1.10),
    fill_mode="reflect"
)

# ============================================================
# CREATE OUTPUT FOLDERS
# ============================================================

if os.path.exists(OUTPUT_DATASET):
    shutil.rmtree(OUTPUT_DATASET)

os.makedirs(OUTPUT_TRAIN, exist_ok=True)

# ============================================================
# PROCESS EACH CLASS
# ============================================================

print("=" * 70)
print("CREATING FINAL SAFE AUGMENTED DATASET")
print("=" * 70)

for class_name in CLASSES:

    source_class = os.path.join(SOURCE_TRAIN, class_name)
    output_class = os.path.join(OUTPUT_TRAIN, class_name)

    os.makedirs(output_class, exist_ok=True)

    images = [
        f for f in os.listdir(source_class)
        if f.lower().endswith(VALID_EXTENSIONS)
    ]

    random.shuffle(images)

    print("\n" + "-" * 70)
    print("CLASS:", class_name)
    print("Original images:", len(images))

    # --------------------------------------------------------
    # COPY ORIGINAL IMAGES FIRST
    # --------------------------------------------------------

    count = 0

    for file in images:

        source_path = os.path.join(source_class, file)

        try:
            img = Image.open(source_path).convert("RGB")

            # Rename originals sequentially
            output_name = f"{count + 1}.jpg"
            output_path = os.path.join(output_class, output_name)

            img.save(output_path, "JPEG", quality=95)

            count += 1

        except Exception as e:
            print("Error:", file, e)

    original_count = count

    print("Original copied:", original_count)

    # --------------------------------------------------------
    # AUGMENT UNTIL 900
    # --------------------------------------------------------

    if count < TARGET_IMAGES:

        augmentation_needed = TARGET_IMAGES - count

        print("Augmented required:", augmentation_needed)

        generated = 0

        while count < TARGET_IMAGES:

            source_file = random.choice(images)
            source_path = os.path.join(source_class, source_file)

            try:

                img = Image.open(source_path).convert("RGB")

                # Convert image to array
                import numpy as np

                img_array = np.array(img)
                img_array = np.expand_dims(img_array, axis=0)

                generator = datagen.flow(
                    img_array,
                    batch_size=1
                )

                augmented_image = next(generator)[0]

                # Keep valid pixel range
                augmented_image = np.clip(
                    augmented_image, 0, 255
                ).astype("uint8")

                output_name = f"{count + 1}.jpg"
                output_path = os.path.join(
                    output_class,
                    output_name
                )

                Image.fromarray(
                    augmented_image
                ).save(
                    output_path,
                    "JPEG",
                    quality=95
                )

                count += 1
                generated += 1

            except Exception as e:
                print("Augmentation error:", source_file, e)

        print("Augmented generated:", generated)

    # --------------------------------------------------------
    # FINAL COUNT
    # --------------------------------------------------------

    final_count = len([
        f for f in os.listdir(output_class)
        if f.lower().endswith(VALID_EXTENSIONS)
    ])

    print("FINAL:", final_count)

print("\n" + "=" * 70)
print("TRAINING DATASET CREATED")
print("=" * 70)

# ============================================================
# COPY VALIDATION AND TEST WITHOUT AUGMENTATION
# ============================================================

print("\nCopying VALID and TEST sets...")

for source_root, output_root in [
    (OUTPUT_VALID, os.path.join(OUTPUT_DATASET, "valid")),
    (OUTPUT_TEST, os.path.join(OUTPUT_DATASET, "test"))
]:

    if not os.path.exists(source_root):
        continue

    for class_name in CLASSES:

        source_class = os.path.join(source_root, class_name)
        output_class = os.path.join(output_root, class_name)

        if not os.path.exists(source_class):
            continue

        os.makedirs(output_class, exist_ok=True)

        for file in os.listdir(source_class):

            if file.lower().endswith(VALID_EXTENSIONS):

                shutil.copy2(
                    os.path.join(source_class, file),
                    os.path.join(output_class, file)
                )

print("\n" + "=" * 70)
print("FINAL DATASET PATH")
print(OUTPUT_DATASET)
print("=" * 70)