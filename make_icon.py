"""Generates app.ico used by PyInstaller for the exe file."""
from PIL import Image, ImageDraw

def make_frame(size: int) -> Image.Image:
    img  = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    m    = max(2, size // 16)
    draw.ellipse([m, m, size - m, size - m], fill=(46, 160, 67))
    # "T" letterform scaled to icon size
    bar_h = max(2, size // 10)
    cx    = size // 2
    top   = size // 4
    bot   = size - size // 4
    left  = size // 4
    right = size - size // 4
    draw.rectangle([left, top,       right, top + bar_h],     fill="white")
    draw.rectangle([cx - bar_h, top, cx + bar_h, bot],        fill="white")
    return img

sizes = [16, 24, 32, 48, 64, 128, 256]
frames = [make_frame(s) for s in sizes]
frames[0].save("app.ico", format="ICO", sizes=[(s, s) for s in sizes],
               append_images=frames[1:])
print("app.ico created.")
