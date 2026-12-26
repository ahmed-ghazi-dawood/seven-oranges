"""From an empty folder to the pictures and films of the website, in one command:

   python make.py             everything the way it is on the website (takes hours)
   python make.py --quick     everything small and rough, to see if it works; lands in out/quick instead of ../media

It can be stopped and started again, what is finished stays. Needs Blender 4.2 (set BLENDER to its path if it isn't found), ffmpeg,
an NVIDIA RTX graphics card, and Python with Pillow and numpy."""

import glob
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
QUICK = "--quick" in sys.argv
CACHE = os.path.join(HERE, "cache", "quick" if QUICK else "full")
OUT = "out/quick" if QUICK else "out"
BLENDER = (
    os.environ.get("BLENDER")
    or shutil.which("blender")
    or next(iter(sorted(glob.glob("C:/Program Files/Blender Foundation/*/blender.exe"), reverse=True)), None)
    or sys.exit("Blender wasn't found. Set BLENDER to the path of its program.")
)
if not shutil.which("ffmpeg"):
    sys.exit("ffmpeg wasn't found.")
# quick: a third as wide and as high
size = lambda w, h: f"{w // 6 * 2}x{h // 6 * 2}" if QUICK else f"{w}x{h}"
some = lambda n: max(4, n // 8) if QUICK else n


def step(what, done, *cmd):
    """one step, unless what it makes is already there"""
    if done and os.path.exists(done):
        return
    print("->", what, flush=True)
    r = subprocess.run(
        [str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if r.returncode:
        sys.exit(f"{(r.stdout + r.stderr)[-2500:]}\nThat didn't work: {what}")


def blender(what, script, done, *args):
    step(what, done, BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", script, "--", *args)


os.makedirs("out/site", exist_ok=True)
os.makedirs(OUT, exist_ok=True)
for name in ("label", "carton", "grade"):
    step(name, None, sys.executable, name + ".py")
# the juice: one simulation for the leap out of the bottle, one for the wave that floods the lens
leap, wave = os.path.join(CACHE, "leap"), os.path.join(CACHE, "wave")
blender(
    "simulating the leap",
    "sim.py",
    f"{leap}/mesh/fluid_mesh_0088.bobj.gz",
    "--cache",
    leap,
    "--res",
    70 if QUICK else 200,
    "--frames",
    88,
    "--pop",
    6,
    "--seed",
    21,
    "--wild",
    0.28,
    "--lean",
    "3,15.5",
    "--push",
    1.07,
    "--tension",
    0.22,
)
blender(
    "packing the leap",
    "pack.py",
    f"{leap}/pack/0088.npz",
    "--cache",
    leap,
    "--k",
    0.04,
    "--close",
    0.03,
    "--skip",
)
blender(
    "simulating the wave",
    "flood.py",
    f"{wave}/mesh/fluid_mesh_0078.bobj.gz",
    "--cache",
    wave,
    "--res",
    70 if QUICK else 170,
    "--frames",
    78,
)
blender(
    "packing the wave",
    "pack.py",
    f"{wave}/pack/0078.npz",
    "--cache",
    wave,
    "--box",
    "-0.5,0.5,-0.07,0.09,-0.34,0.42",
    "--k",
    0.04,
    "--skip",
)
# ---------- the opening film ----------
blender(
    "filming the opening, 331 frames",
    "shot.py",
    f"{OUT}/open/f_0330.png",
    "--cache",
    leap,
    "--wave",
    wave,
    "--size",
    size(1600, 900),
    "--samples",
    some(48),
    "--out",
    f"{OUT}/open",
)
# the sun leaves two hard white chips on the bottle's shoulder: they come off the finished pictures
step("cleaning the bottle", None, sys.executable, "clean.py", f"{OUT}/open")
# ---------- the photographs, and the oranges that roll in ----------
blender(
    "the big photograph",
    "shot.py",
    f"{OUT}/site/beauty/f_0000.png",
    "--cache",
    leap,
    "--way",
    "hero",
    "--shift",
    -0.20,
    "--twist",
    64,
    "--pop",
    128,
    "--size",
    "3200x1800" if not QUICK else "640x360",
    "--samples",
    some(180),
    "--stills",
    0,
    "--out",
    f"{OUT}/site/beauty",
)
for n in (6, 12, 24):
    blender(
        f"the box with {n} bottles",
        "stills.py",
        f"{OUT}/site/box{n}.png",
        "--what",
        f"box{n}",
        "--size",
        size(1040, 1200),
        "--samples",
        some(110),
        "--out",
        f"{OUT}/site/box{n}.png",
    )
blender(
    "three bottles, three days",
    "stills.py",
    f"{OUT}/site/days.png",
    "--what",
    "days",
    "--size",
    size(2880, 1620),
    "--samples",
    some(130),
    "--out",
    f"{OUT}/site/days.png",
)
blender(
    "seven oranges roll in, 170 frames",
    "stills.py",
    f"{OUT}/site/roll/f_0169.png",
    "--what",
    "roll",
    "--size",
    size(2160, 570),
    "--samples",
    some(40),
    "--out",
    f"{OUT}/site/roll",
)
step(
    "colours and video files",
    None,
    sys.executable,
    "media.py",
    "stills",
    "roll",
    "open",
    *(["--quick"] if QUICK else []),
)
print("done:", OUT if QUICK else "../media")
