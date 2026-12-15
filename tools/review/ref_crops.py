"""Cut one image per turnaround view (and the close-up) out of the approved sheet.

  python tools/review/ref_crops.py [OUT_DIR]     (default renders/arthur/refcrops)

Boxes are pixel coordinates in docs/reference/page01_img0.png (1672 x 941). Each crop
holds one whole figure, boot sole to hair tips, for tools/review/compare.py.
"""
import os
import sys

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BOXES = {
    "front": (432, 12, 632, 306),
    "threeq": (632, 12, 800, 306),
    "side": (800, 12, 925, 306),
    "back": (925, 12, 1112, 306),
    "backq": (1112, 12, 1245, 306),
    "closeup": (0, 130, 300, 740),
}


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "renders", "arthur", "refcrops")
    os.makedirs(out, exist_ok=True)
    sheet = Image.open(os.path.join(ROOT, "docs", "reference", "page01_img0.png")).convert("RGB")
    for name, box in BOXES.items():
        path = os.path.join(out, f"ref_{name}.png")
        sheet.crop(box).save(path)
        print("wrote", path)


if __name__ == "__main__":
    main()
