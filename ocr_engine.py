
import subprocess
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
SWIFT_SCRIPT = BASE_DIR / "vision_ocr.swift"


def extract_text(image_path):
    image_path = Path(image_path).resolve()

    if not image_path.exists():
        raise FileNotFoundError(f"Receipt image not found: {image_path}")

    if not SWIFT_SCRIPT.exists():
        raise FileNotFoundError("vision_ocr.swift not found.")

    result = subprocess.run(
        ["swift", str(SWIFT_SCRIPT), str(image_path)],
        capture_output=True,
        text=True,
        timeout=60
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "OCR failed.")

    return result.stdout.strip()


if __name__ == "__main__":
    test_image = BASE_DIR / "test_receipt.png"

    text = extract_text(test_image)

    print("\n--- EXTRACTED RECEIPT TEXT ---\n")
    print(text)
