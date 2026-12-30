import os
import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator

# Dataset folder
DATASET_PATH = "Coffee Bean Defect Detection.v2i.folder"

# Image parameters
IMAGE_SIZE = (160, 160)
BATCH_SIZE = 8

# Training data augmentation
train_datagen = ImageDataGenerator(
    rescale=1./255,
    rotation_range=20,
    zoom_range=0.2,
    horizontal_flip=True
)

# Validation and Test preprocessing
test_datagen = ImageDataGenerator(
    rescale=1./255
)

# Training dataset
train_data = train_datagen.flow_from_directory(
    os.path.join(DATASET_PATH, "train"),
    target_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    class_mode="categorical"
)

# Validation dataset
valid_data = test_datagen.flow_from_directory(
    os.path.join(DATASET_PATH, "valid"),
    target_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    class_mode="categorical"
)

# Test dataset
test_data = test_datagen.flow_from_directory(
    os.path.join(DATASET_PATH, "test"),
    target_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    class_mode="categorical",
    shuffle=False
)

print("\nDataset Loaded Successfully!")
print("Number of Classes:", len(train_data.class_indices))
print("Class Names:")
print(train_data.class_indices)