"""Encode Contact, the two-turn, 300-frame piece bundled with GlyphLoop.

This authoring tool is shot-specific. It is not needed to build or play the saver.
"""

import argparse
import math
import os
import struct
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

R, C = 120, 320

FRAMES = 300

PREVIEW = (0, 38, 74, 130, 210, 299)
TAU = np.pi * 2
F = "f"
# The space at palette index zero stays RGB (0,0,0) through post-processing.
INK = " .,:-=+*xvoaenq&0OK@%8WMB#$|/\\_~"
FG = len(INK)


def load(name):
    rgb = sp.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-i",
            str(name),
            "-an",
            "-frames:v",
            str(FRAMES + 1),
            "-vf",
            "scale=640:344:flags=area,pad=640:360:0:8:black",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    if len(rgb) != FRAMES * 640 * 360 * 3:
        raise ValueError(f"Expected exactly {FRAMES} frames")
    a = np.frombuffer(rgb, np.uint8).reshape(FRAMES, R, 3, C, 2, 3)
    q = a.mean((2, 4), dtype=F) / 255
    luma = q[..., 0] * 0.32 + q[..., 1] * 0.53 + q[..., 2] * 0.15
    # The hands do not move in this shot. Remove low-level compression shimmer.
    for side in (slice(0, 128), slice(194, None)):
        luma[:, :, side] = luma[:, :, side].mean(0)
    # The source contains two rotations, plus a few extra lead-in frames at the end.
    z = luma[:, 40:82, 132:192]
    period = min(range(290, 299), key=lambda j: float(abs(z[0] - z[j]).mean()))
    print("Rotations close at", period, "of", len(z), "frames", flush=True)
    t = np.arange(FRAMES) * period / FRAMES
    n = t.astype(int)
    w = (t - n)[:, None, None].astype(F)
    return luma[n] * (1 - w) + luma[n + 1] * w


def bitmap(ch, scale=1):
    if ch == " ":
        return np.zeros((9 * scale, 6 * scale), F)
    f = ImageFont.truetype(
        str(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "consolab.ttf"), 64
    )
    asc, desc = f.getmetrics()
    a = Image.new("L", (52, asc + desc + 12))
    ImageDraw.Draw(a).text((26, asc + 5), ch, font=f, anchor="ms", fill=255)
    if not a.getbbox():
        raise ValueError(f"Missing glyph: {ch!r}")
    a = a.crop(a.getbbox())
    k = min(5.45 * scale / a.width, 8 * scale / a.height, 0.178 * scale)
    a = a.resize(
        (max(1, round(a.width * k)), max(1, round(a.height * k))),
        Image.Resampling.LANCZOS,
    )
    b = Image.new("L", (6 * scale, 9 * scale))
    ypos = (b.height - a.height) // 2
    if ch in ".,_":
        ypos = b.height - a.height - 1
    b.paste(a, ((b.width - a.width) // 2, ypos))
    return (np.asarray(b, dtype=F) / 255) ** 0.83


def palette():
    # Warm pigments for the two hands; cold luminous alloy for the central turn.
    fgs = []
    glyphs = np.stack([bitmap(c) for c in INK])[None, :, :, :, None]
    for stops in (
        [(33, 18, 17), (143, 76, 30), (245, 157, 66), (255, 212, 142), (255, 250, 210)],
        [(29, 21, 24), (142, 76, 37), (236, 151, 89), (255, 208, 156), (255, 250, 228)],
        [
            (15, 26, 43),
            (48, 107, 148),
            (88, 202, 226),
            (181, 245, 251),
            (255, 255, 255),
        ],
    ):
        t = np.linspace(0, 1, 64, dtype=F)
        c = np.stack(
            [np.interp(t**0.76, np.linspace(0, 1, len(stops)), r) for r in zip(*stops)],
            axis=-1,
        ).astype(F)
        ink = c[:, None, None, None, :]
        fgs.append((ink * glyphs).reshape(-1, 9, 6, 3))
    return np.concatenate(fgs).clip(0, 255).astype("u1")


def tonemap(atlas, examples):
    # Lock exposure over several turns, not per-frame, to avoid brightness pumping.
    sample = np.concatenate([atlas[m[::2, ::2]].ravel() for m in examples])
    lo, hi = np.percentile(sample, [1, 99.5])
    white = max(hi, 232)
    curve = (
        (np.clip((np.arange(256) - lo) / (white - lo), 0, 1) ** 0.83 * 254)
        .round()
        .astype("u1")
    )
    print("Exposure:", lo, hi, "white", white, flush=True)
    return curve[atlas]


def glow(a, radius):
    return (
        np.asarray(
            Image.fromarray((a * 255).clip(0, 255).astype("u1")).filter(
                ImageFilter.GaussianBlur(radius)
            ),
            dtype=F,
        )
        / 255
    )


def ids(chars, pal):
    return np.array([pal.index(c) for c in chars], np.int32)


class Spindle:
    def __init__(self, luma):
        self.luma = luma
        x = np.arange(C, dtype=F)[None, :]
        self.u = (x - 160.6) * 6
        rng = np.random.default_rng(1716)
        # Keep the original dither sequence so only the background changes.
        self.rand, _, self.twist, self.dith = rng.random((4, R, C), dtype=F)
        self.metal = (x > 128) & (x < 194)
        self.family = np.where(self.metal, 2, (x > 160).astype("i"))
        self.hands = ids("..:-~=+xvoa%0K8&WMB#", INK)
        self.pearl = ids("..:-=+xvoe0&%8B#@M#", INK)
        self.marks = ids("  ..,.:+-xv*oaeq0%K8&WMB#@$", INK)

    def foreground(self, luma, phase, pulse):
        gy, gx = np.gradient(luma)
        gy = gy * 0.79
        g = np.hypot(gx, gy)
        # Sharpen the cuts in the knot. Keep small characters in the half-lit creases.
        boost = 0.21 * (luma - glow(luma, 0.97))
        z = np.clip(luma + boost, 0, 1)
        trace = np.exp(-(((abs(self.u) - 246 - 420 * (1 - math.cos(phase))) / 90) ** 2))
        z = np.minimum(1, z * (1 + 0.085 * trace + 0.077 * pulse * self.metal))
        val = np.clip(z + (self.dith - 0.5) * 0.064, 0, 1)
        order = np.where(
            self.metal,
            self.pearl[(val * (len(self.pearl) - 1)).round().astype("i")],
            self.hands[(val * (len(self.hands) - 1)).round().astype("i")],
        )
        # Individual glyphs follow the local tangents of the hand and engraved bands.
        slash = np.where(gx * gy > 0, INK.index("/"), INK.index("\\"))
        tangent = np.where(
            abs(gx) > 2 * abs(gy),
            INK.index("|"),
            np.where(abs(gy) > 1.9 * abs(gx), INK.index("="), slash),
        )
        order = np.where((g > 0.11) & (z < 0.51) & (z > 0.092), tangent, order)
        alt = self.marks[
            np.clip(
                (val * 23 + (self.rand - 0.5) * 5 + 2).astype("i"),
                0,
                len(self.marks) - 1,
            )
        ]
        order = np.where((self.twist > 0.50) & (z > 0.39), alt, order)
        return (self.family * 64 + (z * 63).round().astype("i")) * FG + order

    def __call__(self, i):
        phase = TAU * i / FRAMES
        pulse = (0.5 + 0.5 * math.cos(4 * phase)) ** 3
        luma = self.luma[i]
        ink = self.foreground(luma, phase, pulse)
        return np.where(luma > 0.056, ink, 0).astype("<u2")


def build(source: Path, output: Path) -> None:
    scene = Spindle(load(source))
    atlas = tonemap(palette(), [scene(i) for i in PREVIEW])
    workers = min(6, max(1, (os.cpu_count() or 2) // 2))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        frames = np.stack(list(pool.map(scene, range(FRAMES))))
    # Keep only referenced tiles and merge identical entries. A frame stores changed cells only.
    palette_ids = np.flatnonzero(np.bincount(frames.ravel()))
    tiles, which = np.unique(
        atlas[palette_ids].reshape(len(palette_ids), -1), axis=0, return_inverse=True
    )
    remap = np.zeros(len(atlas), "<u2")
    remap[palette_ids] = which.ravel()
    frames = remap[frames]
    tiles = tiles.reshape(-1, 9, 6, 3)
    bgra = np.full((*tiles.shape[:-1], 4), 255, "u1")
    bgra[:, :, :, :3] = tiles[:, :, :, ::-1]
    with output.open("xb") as out:
        out.write(struct.pack("<4sII", b"GLY1", len(tiles), FRAMES))
        out.write(bgra.tobytes())
        last = np.full((R, C), 65535, "<u2")
        for f in frames:
            pos = np.flatnonzero(f != last)
            out.write(struct.pack("<I", len(pos)))
            out.write(np.column_stack((pos, f.ravel()[pos])).astype("<u2").tobytes())
            last = f
    print(f"{len(tiles)} tiles written to {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Local 300-frame source shot")
    parser.add_argument("output", type=Path, help="New .gly file (never overwritten)")
    args = parser.parse_args()
    if not args.source.is_file() or args.source.suffix.lower() != ".mp4":
        parser.error("Supply a local MP4")
    if args.output.suffix.lower() != ".gly" or args.output.exists():
        parser.error("Use a new .gly output path")
    build(args.source.resolve(), args.output)


if __name__ == "__main__":
    main()
