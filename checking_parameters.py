import tensorflow as tf
import numpy as np
from pathlib import Path
from sklearn.metrics import confusion_matrix, classification_report
import seaborn as sns
import matplotlib.pyplot as plt

PROJECT_DIR = Path(__file__).resolve().parent
EVALUATION_ARTIFACTS_DIR = PROJECT_DIR / "artifacts" / "evaluation"

# ============================================================
# PATHS
# ============================================================

MODEL_PATH = r"C:\coffeebean_MP\coffee_bean_model_final.keras"

TEST_DIR = r"C:\coffeebean_MP\coffee_dataset_final\test"

IMAGE_SIZE = (224, 224)
BATCH_SIZE = 32

# ============================================================
# CLASS NAMES
# ============================================================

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
print("LOADING TRAINED MODEL")
print("=" * 70)

model = tf.keras.models.load_model(MODEL_PATH)

print("\nModel loaded successfully.")
print("Number of output classes:", model.output_shape[-1])

# ============================================================
# LOAD TEST DATA CORRECTLY
# ============================================================

print("\n" + "=" * 70)
print("LOADING TEST DATA")
print("=" * 70)

test_dataset = tf.keras.utils.image_dataset_from_directory(
    TEST_DIR,
    labels="inferred",
    label_mode="int",
    class_names=CLASS_NAMES,
    image_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    shuffle=False
)

print("\nClass order:")
for i, name in enumerate(CLASS_NAMES):
    print(i, "->", name)

# ============================================================
# PREFETCH
# ============================================================

AUTOTUNE = tf.data.AUTOTUNE

test_dataset = test_dataset.prefetch(AUTOTUNE)

# ============================================================
# FINAL TEST EVALUATION
# ============================================================

print("\n" + "=" * 70)
print("FINAL TEST EVALUATION")
print("=" * 70)

test_loss, test_accuracy = model.evaluate(
    test_dataset,
    verbose=1
)

print("\n" + "=" * 70)
print("FINAL TEST RESULTS")
print("=" * 70)

print(f"Test Loss     : {test_loss:.4f}")
print(f"Test Accuracy : {test_accuracy:.4f}")
print(f"Test Accuracy : {test_accuracy * 100:.2f}%")

# ============================================================
# PREDICTIONS
# ============================================================

print("\n" + "=" * 70)
print("GENERATING PREDICTIONS")
print("=" * 70)

y_true = []
y_pred = []

for images, labels in test_dataset:

    predictions = model.predict(
        images,
        verbose=0
    )

    predicted_classes = np.argmax(
        predictions,
        axis=1
    )

    y_true.extend(labels.numpy())
    y_pred.extend(predicted_classes)

y_true = np.array(y_true)
y_pred = np.array(y_pred)

# ============================================================
# CONFUSION MATRIX
# ============================================================

cm = confusion_matrix(
    y_true,
    y_pred,
    labels=np.arange(len(CLASS_NAMES))
)

print("\nConfusion Matrix:")
print(cm)

# ============================================================
# PLOT CONFUSION MATRIX
# ============================================================

plt.figure(figsize=(12, 9))

sns.heatmap(
    cm,
    annot=True,
    fmt="d",
    cmap="magma",
    xticklabels=CLASS_NAMES,
    yticklabels=CLASS_NAMES
)

plt.title(
    "Confusion Matrix - Coffee Bean Defect Classification",
    fontsize=16
)

plt.xlabel("Predicted Class", fontsize=13)
plt.ylabel("Actual Class", fontsize=13)

plt.xticks(
    rotation=45,
    ha="right"
)

plt.yticks(
    rotation=0
)

plt.tight_layout()

EVALUATION_ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
plt.savefig(
    EVALUATION_ARTIFACTS_DIR / "final_test_confusion_matrix.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()

# ============================================================
# CLASSIFICATION REPORT
# ============================================================

print("\n" + "=" * 70)
print("CLASSIFICATION REPORT")
print("=" * 70)

print(
    classification_report(
        y_true,
        y_pred,
        target_names=CLASS_NAMES,
        digits=4
    )
)

print("\n" + "=" * 70)
print("EVALUATION COMPLETED")
print("=" * 70)