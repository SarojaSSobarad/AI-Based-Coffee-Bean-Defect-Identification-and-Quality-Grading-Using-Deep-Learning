from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import tensorflow as tf

from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

PROJECT_DIR = Path(__file__).resolve().parent
DATASET_PATH = PROJECT_DIR / "coffee_dataset_final"
TEST_PATH = DATASET_PATH / "test"
MODEL_PATH = PROJECT_DIR / "coffee_bean_model_final.keras"
if not MODEL_PATH.is_file():
    MODEL_PATH = PROJECT_DIR / "best_coffee_model.keras"
EVALUATION_ARTIFACTS_DIR = PROJECT_DIR / "artifacts" / "evaluation"

IMAGE_SIZE = (224, 224)
BATCH_SIZE = 32


if not MODEL_PATH.is_file():
    raise FileNotFoundError(
        "No trained model found. Expected coffee_bean_model_final.keras "
        "or best_coffee_model.keras in the project folder."
    )
if not TEST_PATH.is_dir():
    raise FileNotFoundError(f"Test dataset directory not found: {TEST_PATH}")

print(f"Loading model: {MODEL_PATH.name}")
model = tf.keras.models.load_model(MODEL_PATH)
test_ds = tf.keras.utils.image_dataset_from_directory(
    TEST_PATH,
    image_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    shuffle=False,
)

class_names = [
    "Severe Insect Damage" if name == "Severe Insect Damange" else name
    for name in test_ds.class_names
]
if model.output_shape[-1] != len(class_names):
    raise ValueError(
        f"Model outputs {model.output_shape[-1]} classes, "
        f"but the test split contains {len(class_names)}."
    )

test_labels = np.concatenate(
    [labels.numpy() for _, labels in test_ds],
    axis=0,
)
predictions = model.predict(test_ds, verbose=1)
y_pred = np.argmax(predictions, axis=1)
y_true = test_labels.astype(np.int64)
labels = np.arange(len(class_names))
cm = confusion_matrix(y_true, y_pred, labels=labels)

print(f"\nHeld-out test images: {len(y_true)}")
print(f"Test accuracy: {accuracy_score(y_true, y_pred) * 100:.2f}%")
print("\nPer-class test metrics:")
print(
    classification_report(
        y_true,
        y_pred,
        labels=labels,
        target_names=class_names,
        digits=4,
        zero_division=0,
    )
)

plt.figure(figsize=(12, 10))
sns.heatmap(
    cm,
    annot=True,
    fmt="d",
    cmap="magma",
    xticklabels=class_names,
    yticklabels=class_names,
    linewidths=0.5,
)
plt.title("Confusion Matrix - Held-out Coffee Bean Test Set", fontsize=16)
plt.xlabel("Predicted Class", fontsize=12)
plt.ylabel("Actual Class", fontsize=12)
plt.xticks(rotation=45, ha="right")
plt.yticks(rotation=0)
plt.tight_layout()
EVALUATION_ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
plt.savefig(EVALUATION_ARTIFACTS_DIR / "final_test_confusion_matrix.png", dpi=300)
plt.close()