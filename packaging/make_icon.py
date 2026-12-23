"""Generate the application icon (assets/icon.ico + icon.png) with Pillow."""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "assets"


def make(size=512):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    grad = Image.new("RGBA", (size, size))
    gd = ImageDraw.Draw(grad)
    for y in range(size):
        t = y / size
        gd.line([(0, y), (size, y)], fill=(int(124 + (59 - 124) * t), int(58 + (130 - 58) * t), int(237 + (246 - 237) * t), 255))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([8, 8, size - 8, size - 8], radius=int(size * 0.22), fill=255)
    img.paste(grad, (0, 0), mask)
    w = int(size * 0.045)
    cy, s = size // 2, size
    white = (255, 255, 255, 255)
    d.line([(s * 0.26, cy), (s * 0.74, cy)], fill=white, width=int(w * 1.6))
    for x0, x1, h in ((0.17, 0.22, 0.12), (0.22, 0.28, 0.19), (0.72, 0.78, 0.19), (0.78, 0.83, 0.12)):
        d.rounded_rectangle([s * x0, cy - s * h, s * x1, cy + s * h], radius=int(w * 0.8), fill=white)
    return img


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    img = make()
    img.save(OUT / "icon.png")
    img.save(OUT / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("icon written to", OUT)
