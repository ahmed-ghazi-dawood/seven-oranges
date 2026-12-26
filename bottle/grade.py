"""The colour grade of the bottle film, as a table every program can use:  python grade.py  ->  grade.cube
Bright juice and orange peel lean towards pink when a picture is developed (the film look pulls strong orange to salmon). This turns those hues
back to the orange of the juice and leaves the sky, the cap and the paper alone."""

import numpy as np

N = 49
M1 = np.array(
    [
        [0.4122214708, 0.5363325363, 0.0514459929],
        [0.2119034982, 0.6806995451, 0.1073969566],
        [0.0883024619, 0.2817188376, 0.6299787005],
    ]
)
M2 = np.array(
    [
        [0.2104542553, 0.7936177850, -0.0040720468],
        [1.9779984951, -2.4285922050, 0.4505937099],
        [0.0259040371, 0.7827717662, -0.8086757660],
    ]
)
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
enc = lambda c: np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - 0.055)
smooth = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def grade(rgb):
    lab = np.cbrt(lin(rgb) @ M1.T) @ M2.T
    L, C, h = (
        lab[..., 0],
        np.hypot(lab[..., 1], lab[..., 2]),
        np.degrees(np.arctan2(lab[..., 2], lab[..., 1])),
    )
    warm = smooth(h, 8, 30) * (1 - smooth(h, 66, 84)) * smooth(C, 0.045, 0.11)
    goal = 66.0
    h2 = h + (goal - h) * 0.68 * warm * (h < goal)
    C2 = C * (1 + 0.03 * warm * smooth(L, 0.62, 0.80) * (1 - smooth(C, 0.17, 0.22)))
    a = np.radians(h2)
    lab = np.stack([L, C2 * np.cos(a), C2 * np.sin(a)], -1)
    out = (lab @ np.linalg.inv(M2).T) ** 3 @ np.linalg.inv(M1).T
    return np.clip(enc(out), 0, 1)


if __name__ == "__main__":
    g = np.linspace(0, 1, N)
    b, gr, r = np.meshgrid(g, g, g, indexing="ij")
    out = grade(np.stack([r, gr, b], -1)).reshape(-1, 3)
    with open("grade.cube", "w") as f:
        f.write(f"LUT_3D_SIZE {N}\n")
        np.savetxt(f, out, "%.6f")
    print("grade.cube", N)
