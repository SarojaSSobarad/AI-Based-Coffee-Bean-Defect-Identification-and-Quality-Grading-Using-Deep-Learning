import os
import numpy as np
import tensorflow as tf
from PIL import Image
import matplotlib.pyplot as plt

# ============================================================
# PATHS
# ============================================================

MODEL_PATH = r"C:\coffeebean_MP\coffee_bean_model_final.keras"

NEW_IMAGE_DIR = r"C:\coffeebean_MP\new_test_images"

# ============================================================
# SETTINGS
# ============================================================

IMAGE_SIZE = (224, 224)

CLASS_NAMES = [
    "Full Black",
    "Full Sour",
    "Healthy",
    "Partial Black",
    "Partial Sour",
    "Severe Insect Damange",
    "Slight Insect Damage"
]

# ============================================================
# LOAD MODEL
# ============================================================

print("=" * 70)
print("LOADING COFFEE BEAN MODEL")
print("=" * 70)

model = tf.keras.models.load_model(MODEL_PATH)

print("Model loaded successfully.")
print("Output classes:", model.output_shape[-1])

# ============================================================
# GET IMAGE FILES
# ============================================================

valid_extensions = (
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".webp"
)

image_files = [
    f for f in os.listdir(NEW_IMAGE_DIR)
    if f.lower().endswith(valid_extensions)
]

if len(image_files) == 0:
    print("\nNo images found.")
    print("Put new images inside:")
    print(NEW_IMAGE_DIR)
    exit()

print("\nNew images found:", len(image_files))

# ============================================================
# PREDICT EACH IMAGE
# ============================================================

for image_name in image_files:

    image_path = os.path.join(
        NEW_IMAGE_DIR,
        image_name
    )

    try:

        # ----------------------------------------------------
        # LOAD IMAGE
        # ----------------------------------------------------

        image = Image.open(image_path).convert("RGB")

        # ----------------------------------------------------
        # RESIZE
        # ----------------------------------------------------

        resized_image = image.resize(IMAGE_SIZE)

        # ----------------------------------------------------
        # CONVERT TO ARRAY
        # ----------------------------------------------------

        image_array = np.array(
            resized_image,
            dtype=np.float32
        )

        # ----------------------------------------------------
        # ADD BATCH DIMENSION
        # ----------------------------------------------------

        image_array = np.expand_dims(
            image_array,
            axis=0
        )

        # ----------------------------------------------------
        # PREDICTION
        # ----------------------------------------------------

        predictions = model.predict(
            image_array,
            verbose=0
        )[0]

        predicted_index = np.argmax(predictions)

        predicted_class = CLASS_NAMES[
            predicted_index
        ]

        confidence = predictions[
            predicted_index
        ] * 100

        # ----------------------------------------------------
        # SECOND BEST PREDICTION
        # ----------------------------------------------------

        sorted_indices = np.argsort(
            predictions
        )[::-1]

        second_index = sorted_indices[1]

        second_class = CLASS_NAMES[
            second_index
        ]

        second_confidence = predictions[
            second_index
        ] * 100

        # ----------------------------------------------------
        # DISPLAY RESULT
        # ----------------------------------------------------

        print("\n" + "-" * 70)

        print("Image:", image_name)

        print(
            "Predicted Class:",
            predicted_class
        )

        print(
            f"Confidence      : {confidence:.2f}%"
        )

        print(
            "Second Prediction:",
            second_class
        )

        print(
            f"Second Confidence: {second_confidence:.2f}%"
        )

        # ----------------------------------------------------
        # DISPLAY IMAGE
        # ----------------------------------------------------

        plt.figure(figsize=(5, 5))

        plt.imshow(image)

        plt.title(
            f"{predicted_class}\n"
            f"Confidence: {confidence:.2f}%"
        )

        plt.axis("off")

        plt.tight_layout()

        plt.show()

    except Exception as e:

        print(
            f"\nERROR processing {image_name}: {e}"
        )

# ============================================================
# COMPLETED
# ============================================================

print("\n" + "=" * 70)
print("NEW IMAGE TESTING COMPLETED")
print("=" * 70)