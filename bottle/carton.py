"""The print on the boxes: the seven dots, the name and how many bottles are in it."""

import sys

from PIL import Image, ImageDraw, ImageFont


def font(px, weight=800, width=88):
    t = ImageFont.truetype("fonts/Bricolage.ttf", px)
    t.set_variation_by_axes(
        [
            {"Optical Size": 96, "Width": width, "Weight": weight}.get(
                a["name"].decode() if isinstance(a["name"], bytes) else a["name"], a["default"]
            )
            for a in t.get_variation_axes()
        ]
    )
    return t


def side(w, h, count, file, k=1000):
    """one long side of a box, w x h in Blender units"""
    im = Image.new("RGB", (round(w * k), round(h * k)), "#FFF1D6")
    d = ImageDraw.Draw(im)
    W, H = im.size
    r = H * 0.062
    cx, cy = H * 0.30, H * 0.5
    import math

    for i in range(7):
        a = math.radians(60 * i + 30)
        q = 0 if i == 6 else r * 2.36
        x, y = cx + q * math.cos(a), cy + q * math.sin(a)
        d.ellipse((x - r, y - r, x + r, y + r), fill="#EE7F14")
    f = font(round(H * 0.235))
    [
        d.text((cx + H * 0.30, cy + dy * H), t, font=f, fill="#3B1D06", anchor="ls")
        for t, dy in (("Seven", -0.035), ("Oranges", 0.165))
    ]
    d.text(
        (W - H * 0.16, H * 0.845),
        str(count),
        font=font(round(H * 0.62), 800, 80),
        fill="#EE7F14",
        anchor="rs",
    )
    im.save(file)


if __name__ == "__main__":
    for n, w in ((6, 2.36), (12, 3.10), (24, 4.60)):
        side(w, 1.02, n, f"out/box{n}.png")
