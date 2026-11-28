"""Creates app/resources/icons/pashtotype.ico (needs Pillow: pip install pillow). Re-run after changing the design."""
import pathlib

from PIL import Image, ImageDraw

OUT = pathlib.Path(__file__).resolve().parents[1] / "app/resources/icons/pashtotype.ico"
NAVY, TURQUOISE, DARK_TURQUOISE, WHITE = (30, 58, 138), (20, 184, 166), (13, 120, 108), (255, 255, 255)


def draw(size=1024):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    u = size / 100
    d.rounded_rectangle([4 * u, 4 * u, 96 * u, 96 * u], radius=20 * u, fill=NAVY)                       # app tile
    d.rounded_rectangle([20 * u, 24 * u, 80 * u, 82 * u], radius=11 * u, fill=DARK_TURQUOISE)           # keycap: side wall
    d.rounded_rectangle([20 * u, 18 * u, 80 * u, 74 * u], radius=11 * u, fill=TURQUOISE)                # keycap: top face
    d.rectangle([34 * u, 31 * u, 66 * u, 41 * u], fill=WHITE)                                           # a "T" (for Type)
    d.rectangle([45 * u, 31 * u, 55 * u, 63 * u], fill=WHITE)
    return img


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    draw().save(OUT, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("wrote", OUT)
