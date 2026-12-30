import os
import random
from PIL import Image, ImageEnhance, ImageOps
from torchvision import transforms

# ============================================================
# CONFIGURATION
# ============================================================

SOURCE_DIR = r"C:\coffeebean_MP\coffee_dataset_clean"
OUTPUT_DIR = r"C:\coffeebean_MP\coffee_dataset_augmented"

TARGET_COUNT = 900

TRAIN_DIR = os.path.join(SOURCE_DIR, "train")
OUTPUT_TRAIN_DIR = os.path.join(OUTPUT_DIR, "train")

VALID_DIR = os.path.join(SOURCE_DIR, "valid")
TEST_DIR = os.path.join(SOURCE_DIR, "test")

# Reproducibility
random.seed(42)

# ============================================================
# CREATE OUTPUT DIRECTORIES
# ============================================================

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(OUTPUT_TRAIN_DIR, exist_ok=True)

# ============================================================
# AUGMENTATION TRANSFORMATIONS
# ============================================================
#
# Moderate transformations are used so that the actual coffee
# defect characteristics are not destroyed.
#
# NO vertical flip
# NO extreme rotation
# NO heavy distortion
# NO aggressive color changes
#
# ============================================================

augmentation = transforms.Compose([
    transforms.RandomHorizontalFlip(p=0.5),

    transforms.RandomRotation(
        degrees=15
    ),

    transforms.RandomResizedCrop(
        size=224,
        scale=(0.90, 1.0),
        ratio=(0.90, 1.10)
    ),

    transforms.ColorJitter(
        brightness=0.15,
        contrast=0.15,
        saturation=0.10,
        hue=0.02
    ),
])

# ============================================================
# GET VALID IMAGE FILES
# ============================================================

VALID_EXTENSIONS = (
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".webp"
)


def get_images(folder):

    images = []

    if not os.path.exists(folder):
        return images

    for filename in os.listdir(folder):

        if filename.lower().endswith(VALID_EXTENSIONS):

            images.append(
                os.path.join(folder, filename)
            )

    return images


# ============================================================
# SAVE ORIGINAL TRAINING IMAGES
# ============================================================

def copy_original_images():

    print("\n" + "=" * 70)
    print("COPYING ORIGINAL TRAINING IMAGES")
    print("=" * 70)

    classes = sorted(
        [
            d for d in os.listdir(TRAIN_DIR)
            if os.path.isdir(os.path.join(TRAIN_DIR, d))
        ]
    )

    for class_name in classes:

        source_class = os.path.join(
            TRAIN_DIR,
            class_name
        )

        output_class = os.path.join(
            OUTPUT_TRAIN_DIR,
            class_name
        )

        os.makedirs(output_class, exist_ok=True)

        images = get_images(source_class)

        for image_path in images:

            filename = os.path.basename(image_path)

            destination = os.path.join(
                output_class,
                filename
            )

            # Open and save through PIL to ensure valid image
            try:

                image = Image.open(image_path).convert("RGB")

                image.save(
                    destination,
                    quality=95
                )

            except Exception as e:

                print(
                    f"Skipping invalid image: {image_path}"
                )
                print(e)

        print(
            f"{class_name:<30} : "
            f"{len(images)} original images"
        )


# ============================================================
# AUGMENT EACH CLASS TO 900
# ============================================================

def augment_classes():

    print("\n" + "=" * 70)
    print("AUGMENTING TRAINING DATA")
    print("=" * 70)

    classes = sorted(
        [
            d for d in os.listdir(TRAIN_DIR)
            if os.path.isdir(os.path.join(TRAIN_DIR, d))
        ]
    )

    for class_name in classes:

        source_class = os.path.join(
            TRAIN_DIR,
            class_name
        )

        output_class = os.path.join(
            OUTPUT_TRAIN_DIR,
            class_name
        )

        images = get_images(source_class)

        original_count = len(images)

        print("\n" + "-" * 70)
        print(f"Class: {class_name}")
        print(f"Original images : {original_count}")
        print(f"Target images   : {TARGET_COUNT}")

        # ----------------------------------------------------
        # Already >= 900
        # ----------------------------------------------------

        if original_count >= TARGET_COUNT:

            print(
                "Already has 900 or more images."
            )

            continue

        required = TARGET_COUNT - original_count

        print(
            f"Images to generate : {required}"
        )

        generated = 0

        while generated < required:

            # Randomly select an original image
            image_path = random.choice(images)

            try:

                image = Image.open(
                    image_path
                ).convert("RGB")

                # Apply augmentation
                augmented = augmentation(image)

                # Unique filename
                new_filename = (
                    f"aug_{generated + 1:04d}.jpg"
                )

                output_path = os.path.join(
                    output_class,
                    new_filename
                )

                augmented.save(
                    output_path,
                    quality=95
                )

                generated += 1

            except Exception as e:

                print(
                    f"Error processing {image_path}: {e}"
                )

        print(
            f"Generated : {generated}"
        )

        print(
            f"Final     : "
            f"{original_count + generated}"
        )


# ============================================================
# VERIFY FINAL COUNTS
# ============================================================

def verify_dataset():

    print("\n" + "=" * 70)
    print("FINAL TRAINING DATASET")
    print("=" * 70)

    total = 0

    classes = sorted(
        [
            d for d in os.listdir(OUTPUT_TRAIN_DIR)
            if os.path.isdir(
                os.path.join(
                    OUTPUT_TRAIN_DIR,
                    d
                )
            )
        ]
    )

    for class_name in classes:

        class_dir = os.path.join(
            OUTPUT_TRAIN_DIR,
            class_name
        )

        count = len(
            get_images(class_dir)
        )

        total += count

        print(
            f"{class_name:<30} : "
            f"{count} images"
        )

    print("-" * 70)

    print(
        f"TOTAL TRAIN IMAGES : {total}"
    )

    print("=" * 70)


# ============================================================
# COPY VALIDATION AND TEST DATA
# ============================================================

def copy_validation_and_test():

    print("\n" + "=" * 70)
    print("COPYING VALIDATION AND TEST DATA")
    print("=" * 70)

    for split_name, source_dir in [
        ("valid", VALID_DIR),
        ("test", TEST_DIR)
    ]:

        output_dir = os.path.join(
            OUTPUT_DIR,
            split_name
        )

        os.makedirs(
            output_dir,
            exist_ok=True
        )

        classes = sorted(
            [
                d for d in os.listdir(source_dir)
                if os.path.isdir(
                    os.path.join(
                        source_dir,
                        d
                    )
                )
            ]
        )

        for class_name in classes:

            source_class = os.path.join(
                source_dir,
                class_name
            )

            output_class = os.path.join(
                output_dir,
                class_name
            )

            os.makedirs(
                output_class,
                exist_ok=True
            )

            images = get_images(source_class)

            for image_path in images:

                filename = os.path.basename(
                    image_path
                )

                destination = os.path.join(
                    output_class,
                    filename
                )

                try:

                    image = Image.open(
                        image_path
                    ).convert("RGB")

                    image.save(
                        destination,
                        quality=95
                    )

                except Exception as e:

                    print(
                        f"Skipping: {image_path}"
                    )
                    print(e)

            print(
                f"{split_name:<8} | "
                f"{class_name:<30} | "
                f"{len(images)} images"
            )


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    print("\n")
    print("=" * 70)
    print("COFFEE BEAN DATASET AUGMENTATION")
    print("=" * 70)

    print(
        f"\nSource : {SOURCE_DIR}"
    )

    print(
        f"Output : {OUTPUT_DIR}"
    )

    print(
        f"Target : {TARGET_COUNT} images/class"
    )

    # Step 1
    copy_original_images()

    # Step 2
    augment_classes()

    # Step 3
    copy_validation_and_test()

    # Step 4
    verify_dataset()

    print("\n" + "=" * 70)
    print("AUGMENTATION COMPLETED")
    print("=" * 70)

    print(
        f"\nFinal dataset:"
    )

    print(
        OUTPUT_DIR
    )

    print(
        "\nIMPORTANT:"
    )

    print(
        "TRAIN  -> Original + augmented images"
    )

    print(
        "VALID  -> Original images only"
    )

    print(
        "TEST   -> Original images only"
    )

    print(
        "\nDo NOT augment VALID or TEST."
    )