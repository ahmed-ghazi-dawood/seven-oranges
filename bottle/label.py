"""The print on the glass and the mark: seven dots, one in the middle and six around it.  python label.py"""

import math
from PIL import Image, ImageDraw, ImageFont

F = 4


def font(px, weight=800, width=100):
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


def dots(d, x, y, r, gap, fill):
    for i in range(7):
        a = math.radians(60 * i + 30)
        k = 0 if i == 6 else gap
        d.ellipse(
            [
                x + k * math.cos(a) - r,
                y + k * math.sin(a) - r,
                x + k * math.cos(a) + r,
                y + k * math.sin(a) + r,
            ],
            fill=fill,
        )


if __name__ == "__main__":
    W, H = 1700, 1300
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    dots(d, W / 2, 210, 47, 112, 255)
    for text, y in (("Seven", 370), ("Oranges", 650)):
        t = font(330, 800)
        b = d.textbbox((0, 0), text, font=t)
        d.text((W / 2 - (b[0] + b[2]) / 2, y - 30), text, font=t, fill=255)
    t = font(74, 500)
    text = "Nothing else. 500 ml"
    b = d.textbbox((0, 0), text, font=t)
    d.text((W / 2 - (b[0] + b[2]) / 2, 1090), text, font=t, fill=255)
    im.save("out/label.png")
    print("label", im.size)
