"""Turns the rendered pictures into what the website shows, all with the same colour grade.
python media.py stills       the photographs
python media.py roll         seven oranges rolling in, on the page's cream
python media.py open         the opening film (with out/open.wav as its sound, if there is one)"""

import os
import subprocess
import sys

import numpy as np
from PIL import Image

from grade import grade

N = 65
HERE = os.path.dirname(os.path.abspath(__file__))
QUICK = "--quick" in sys.argv
FROM = "out/quick" if QUICK else "out"
SITE = os.path.join(HERE, FROM if QUICK else "../media")
os.chdir(HERE)
g = np.linspace(0, 1, N)
TABLE = grade(np.stack(np.meshgrid(g, g, g, indexing="ij"), -1)).astype(np.float32)


def graded(a):
    """the grade, looked up in the table and blended between its points"""
    p = np.clip(a, 0, 1) * (N - 1)
    i = np.minimum(p.astype(np.int32), N - 2)
    f = (p - i).astype(np.float32)
    out = 0
    for c in range(8):
        d = [(c >> k) & 1 for k in range(3)]
        out = (
            out
            + TABLE[i[..., 0] + d[0], i[..., 1] + d[1], i[..., 2] + d[2]]
            * np.prod([f[..., k] if d[k] else 1 - f[..., k] for k in range(3)], 0)[..., None]
        )
    return out


def load(f, size=None, on=None):
    im = Image.open(f)
    rgba = im.mode == "RGBA" and on is not None
    if size and im.size != size:
        im = im.resize(size, Image.LANCZOS)
    a = np.asarray(im.convert("RGBA" if rgba else "RGB"), np.float32) / 255
    if not rgba:
        return graded(a)
    return graded(a[..., :3]) * a[..., 3:] + np.array(on, np.float32) / 255 * (1 - a[..., 3:])


def stills():
    for f, to, size, q in (
        ("beauty/f_0000", "bottle", (2880, 1620), 86),
        ("box6", "box6", None, 88),
        ("box12", "box12", None, 88),
        ("box24", "box24", None, 88),
        ("days", "days", None, 86),
    ):
        if os.path.exists(f"{FROM}/site/{f}.png"):
            a = load(f"{FROM}/site/{f}.png", size)
            Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(
                os.path.join(SITE, to + ".jpg"),
                quality=q,
                subsampling=0 if q > 86 else 2,
                optimize=True,
                progressive=True,
            )
            print(to, a.shape[1::-1], os.path.getsize(os.path.join(SITE, to + ".jpg")) // 1024, "KB")


CREAM = (0xFF, 0xF1, 0xD6)


def rolled(i):
    """one picture of the rolling oranges on the page's cream: a little deeper in colour, with warm shadows instead of grey ones"""
    a = np.asarray(Image.open(f"{FROM}/site/roll/f_{i:04d}.png").convert("RGBA"), np.float32) / 255
    c, k = a[..., :3], a[..., 3:]
    t = np.clip((c.max(-1, keepdims=True) - 0.05) / 0.22, 0, 1)
    dark = 1 - t * t * (3 - 2 * t)
    c = graded(c) ** 1.2
    c = c * (1 - dark) + np.array([0.46, 0.24, 0.07], np.float32) * dark
    k = k * (1 - 0.36 * dark)
    out = c * k + np.array(CREAM, np.float32) / 255 * (1 - k)
    return (out * 255 + 0.5).astype(np.uint8)


def roll():
    from concurrent.futures import ProcessPoolExecutor

    n = len([f for f in os.listdir(f"{FROM}/site/roll") if f.startswith("f_")])
    w, h = Image.open(f"{FROM}/site/roll/f_0000.png").size
    to = os.path.join(SITE, "oranges.mp4")
    p = subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{w}x{h}",
            "-r",
            "60",
            "-i",
            "-",
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "18",
            "-g",
            "60",
            "-movflags",
            "+faststart",
            to,
        ],
        stdin=subprocess.PIPE,
    )
    with ProcessPoolExecutor(8) as pool:
        for a in pool.map(rolled, range(n), chunksize=4):
            p.stdin.write(a.tobytes())
    p.stdin.close()
    p.wait()
    Image.fromarray(rolled(n - 1)).save(os.path.join(SITE, "oranges.jpg"), quality=90, subsampling=0)
    print("oranges.mp4", n, "frames", round(os.path.getsize(to) / 1e6, 2), "MB")


def open_(folder=f"{FROM}/open", crf="19"):
    """straight through ffmpeg with the same table (grade.cube); the last moments turn into the flat orange of the page"""
    names = sorted(f for f in os.listdir(folder) if f.startswith("f_"))
    n = len(names)
    assert int(names[-1][2:6]) == n - 1, "a picture is missing"
    to = os.path.join(SITE, "open.mp4")
    sound = ["-i", "out/open.wav"] if os.path.exists("out/open.wav") else []
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-framerate",
            "60",
            "-i",
            f"{folder}/f_%04d.png",
            *sound,
            "-vf",
            f"lut3d=grade.cube:interp=tetrahedral,fade=out:start_frame={n - 18}:nb_frames=17:color=0xF09A2C,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            crf,
            "-g",
            "60",
            *(["-c:a", "aac", "-b:a", "192k", "-shortest"] if sound else []),
            "-movflags",
            "+faststart",
            to,
        ],
        check=True,
    )
    print("open.mp4", n, "frames", round(os.path.getsize(to) / 1e6, 2), "MB")
    a = load(f"{folder}/{names[0]}")
    Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(os.path.join(SITE, "open.jpg"), quality=86)


if __name__ == "__main__":
    [{"stills": stills, "roll": roll, "open": open_}[a]() for a in sys.argv[1:] if a != "--quick"]
