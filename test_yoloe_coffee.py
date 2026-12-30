
from pathlib import Path
import cv2
from tkinter import Tk, filedialog
from ultralytics import YOLOE

MODEL_NAME = "yoloe-26s-seg.pt"
CONFIDENCE = 0.10
IMAGE_SIZE = 960

def main():
    root = Tk()
    root.withdraw()

    image_path = filedialog.askopenfilename(
        title="Select an image containing multiple coffee beans",
        filetypes=[
            ("Image files", "*.jpg *.jpeg *.png *.bmp *.webp")
        ],
    )
    root.destroy()

    if not image_path:
        print("No image selected.")
        return

    image = cv2.imread(image_path)
    if image is None:
        print("Could not read the selected image.")
        return

    print(f"Loading {MODEL_NAME}...")
    model = YOLOE(MODEL_NAME)

    print("Setting coffee-bean prompt...")
    model.set_classes(["coffee bean"])

    print("Running local inference...")
    results = model.predict(
        source=image,
        conf=CONFIDENCE,
        imgsz=IMAGE_SIZE,
        device="cpu",
        verbose=False,
    )

    result = results[0]
    annotated = result.plot()

    count = len(result.boxes) if result.boxes is not None else 0
    print(f"Detected instances: {count}")

    if result.boxes is not None:
        for i, box in enumerate(result.boxes, start=1):
            xyxy = box.xyxy[0].cpu().tolist()
            confidence = float(box.conf[0].cpu())
            print(
                f"Bean candidate {i}: "
                f"box={list(map(round, xyxy))}, "
                f"confidence={confidence:.3f}"
            )

    output_dir = Path(__file__).resolve().parent / "artifacts" / "detection"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{Path(image_path).stem}_yoloe.jpg"

    if not cv2.imwrite(str(output_path), annotated):
        raise RuntimeError(f"Could not save output to {output_path}")

    print(f"Annotated image saved to: {output_path.resolve()}")

    cv2.imshow("YOLOE Coffee Bean Detection", annotated)
    print("Press any key in the image window to close it.")
    cv2.waitKey(0)
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
