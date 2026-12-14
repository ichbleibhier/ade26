"""Contact sheet of images with captions.  python tools/review/contact_sheet.py OUT COLS img1 img2 ..."""
import os
import sys

from PIL import Image, ImageDraw


def main():
    out, cols, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    th = 360
    ims = []
    for f in files:
        im = Image.open(f).convert("RGB")
        ims.append((os.path.splitext(os.path.basename(f))[0], im.resize((round(im.width * th / im.height), th))))
    cw = max(i.width for _, i in ims)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (cw + 6), rows * (th + 26)), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    for k, (n, im) in enumerate(ims):
        x, y = (k % cols) * (cw + 6), (k // cols) * (th + 26)
        d.text((x + 6, y + 6), n, fill=(230, 230, 230))
        sheet.paste(im, (x, y + 24))
    sheet.save(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
