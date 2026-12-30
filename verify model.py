import os
import cv2
import numpy as np
import tensorflow as tf
import tkinter as tk
from tkinter import filedialog

# ============================================================
# CONFIGURATION
# ============================================================

MODEL_PATH = r"C:\coffeebean_MP\coffee_bean_model_final.keras"

CLASS_NAMES = [
    "Full Black",
    "Full Sour",
    "Healthy",
    "Partial Black",
    "Partial Sour",
    "Severe Insect Damage",
    "Slight Insect Damage"
]

IMAGE_SIZE = (224, 224)

# ============================================================
# LOAD MODEL
# ============================================================

print("=" * 70)
print("COFFEE BEAN IMAGE PREDICTION")
print("=" * 70)

print("\nLoading model...")

if not os.path.exists(MODEL_PATH):
    print("\nERROR: Model not found:")
    print(MODEL_PATH)
    exit()

model = tf.keras.models.load_model(MODEL_PATH)

print("Model loaded successfully.")
print("Number of output classes:", model.output_shape[-1])

# ============================================================
# SELECT IMAGE MANUALLY
# ============================================================

root = tk.Tk()
root.withdraw()

print("\nSelect an unseen coffee bean image...")

image_path = filedialog.askopenfilename(
    title="Select Coffee Bean Image",
    filetypes=[
        ("Image files", "*.jpg *.jpeg *.png *.bmp"),
        ("All files", "*.*")
    ]
)

root.destroy()

if not image_path:
    print("No image selected.")
    exit()

print("\nSelected image:")
print(image_path)

# ============================================================
# READ IMAGE
# ============================================================

image = cv2.imread(image_path)

if image is None:
    print("\nERROR: Could not read image.")
    exit()

# OpenCV uses BGR.
# Convert to RGB because TensorFlow/Keras expects RGB images.
image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

# Resize
resized = cv2.resize(image_rgb, IMAGE_SIZE)

# ============================================================
# IMPORTANT:
# DO NOT USE preprocess_input()
# DO NOT DIVIDE BY 255 HERE
#
# Your trained model already contains preprocessing layers.
# ============================================================

input_image = np.expand_dims(resized, axis=0)

print("\nInput shape:", input_image.shape)
print("Input range:", input_image.min(), "to", input_image.max())

# ============================================================
# PREDICTION
# ============================================================

predictions = model.predict(input_image, verbose=0)

probabilities = predictions[0]

predicted_index = np.argmax(probabilities)
predicted_class = CLASS_NAMES[predicted_index]
confidence = probabilities[predicted_index] * 100

# ============================================================
# DISPLAY ALL CLASS PROBABILITIES
# ============================================================

print("\n" + "=" * 70)
print("PREDICTION RESULTS")
print("=" * 70)

for i, class_name in enumerate(CLASS_NAMES):
    print(
        f"{class_name:<25} : "
        f"{probabilities[i] * 100:7.2f}%"
    )

print("\n" + "-" * 70)

print("Predicted Class :", predicted_class)
print("Confidence      :", f"{confidence:.2f}%")

print("=" * 70)

# ============================================================
# DISPLAY IMAGE
# ============================================================

display_image = image.copy()

text1 = f"Prediction: {predicted_class}"
text2 = f"Confidence: {confidence:.2f}%"

cv2.putText(
    display_image,
    text1,
    (20, 40),
    cv2.FONT_HERSHEY_SIMPLEX,
    0.9,
    (0, 255, 0),
    2
)

cv2.putText(
    display_image,
    text2,
    (20, 80),
    cv2.FONT_HERSHEY_SIMPLEX,
    0.8,
    (0, 255, 0),
    2
)

cv2.imshow("Coffee Bean Prediction", display_image)

print("\nPress any key on the image window to close.")

cv2.waitKey(0)
cv2.destroyAllWindows()