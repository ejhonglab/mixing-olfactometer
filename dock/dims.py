"""Dimension lines on the pictures: the size of what is drawn along x, y and z.

:func:`render` draws a picture as ``cad_render.render`` does, a little smaller,
and adds the lines outside it: level sizes below the picture, upright ones
beside it.  An axis that points along the view has no length in the picture,
so its size is written in the corner instead.

This is the same code as cad-render's ``render(..., dimensions=...)``, which is
waiting to be merged there (its ``dimension-lines`` branch, version 0.2.0).
Once ``requirements.txt`` pins that version, this module can go, and
:func:`dock.pictures.draw` can pass ``dimensions`` to ``cad_render.render``.
"""

from __future__ import annotations

from dataclasses import dataclass

import cad_render
import numpy as np
from cad_render import Mesh
from PIL import Image, ImageDraw, ImageFont

GAP, STEP = 16.0, 14.0  # pixels from the picture to the first line, and between lines (plus the text)
INK = (70, 70, 70)
ALONG = 0.45  # an axis that projects shorter than this (of its length) is taken to point along the view


@dataclass
class Extent:
    """A box to put dimension lines on: its low and high corner, the axes to
    show, and a name written before each size."""

    lo: tuple[float, float, float]
    hi: tuple[float, float, float]
    axes: str = "xyz"
    label: str = ""


def extent_of(meshes: list[Mesh], axes: str = "xyz", label: str = "") -> Extent:
    """The box around some meshes."""
    pts = np.vstack([m.vertices for m in meshes])
    return Extent(tuple(pts.min(axis=0)), tuple(pts.max(axis=0)), axes, label)


def basis(view_dir, up=(0, 0, 1)):
    """Right and up of the picture, and the direction looked along (as cad_render has them)."""
    d = np.asarray(view_dir, float)
    d = d / np.linalg.norm(d)
    right = np.cross(d, np.asarray(up, float))
    if np.linalg.norm(right) < 1e-6:
        right = np.cross(d, (0, 1, 0))
    right = right / np.linalg.norm(right)
    return right, np.cross(right, d), d


def size_text(value: float) -> str:
    return f"{value:.0f}" if value >= 100 else f"{value:.1f}".rstrip("0").rstrip(".")


def dimension_lines(extents: list[Extent], points, right, true_up) -> tuple[list[dict], list[tuple[str, str]]]:
    """Where the dimension lines of ``extents`` go, in the picture's plane.

    Returns the lines and the notes.  A line is a dict: ``a`` and ``b`` (the
    3D ends of the box's edge it measures), ``normal`` (the 2D direction, x
    right and y up, in which the line is moved out of the picture), ``out``
    (how far, in model units, to clear everything drawn), ``level`` (lines on
    the same side stack) and ``text``.  A note is for an axis that points
    along the view: its text, and what to write after the units.
    """
    points = np.asarray(points, float)
    plane = np.stack([np.asarray(right, float), np.asarray(true_up, float)])  # (2, 3)
    flat = points @ plane.T
    lines, notes, used = [], [], {}
    for e in extents:
        lo, hi = np.asarray(e.lo, float), np.asarray(e.hi, float)
        name = f"{e.label} " if e.label else ""
        for axis in e.axes:
            i = "xyz".index(axis)
            length = hi[i] - lo[i]
            text = f"{name}{axis} {size_text(length)}"
            along = plane[:, i]  # the axis as drawn, per unit of length
            if np.linalg.norm(along) < ALONG or length <= 0:
                notes.append((text, "(along the view)"))
                continue
            t = along / np.linalg.norm(along)
            normal = np.array([t[1], -t[0]])
            # level lines go below the picture, upright ones to its right
            if (abs(t[0]) >= abs(t[1]) and normal[1] > 0) or (abs(t[0]) < abs(t[1]) and normal[0] < 0):
                normal = -normal
            # of the box's four edges along this axis, the one furthest that way
            j, k = [n for n in range(3) if n != i]
            best = None
            for vj in (lo[j], hi[j]):
                for vk in (lo[k], hi[k]):
                    a, b = lo.copy(), hi.copy()
                    a[j] = b[j] = vj
                    a[k] = b[k] = vk
                    reach = ((a + b) / 2) @ plane.T @ normal
                    if best is None or reach > best[0]:
                        best = (reach, a, b)
            reach, a, b = best
            side = (round(float(normal[0]), 2), round(float(normal[1]), 2))
            level = used.get(side, 0)
            used[side] = level + 1
            lines.append({"a": a, "b": b, "normal": normal, "out": max(float((flat @ normal).max() - reach), 0.0), "level": level, "text": text})
    return lines, notes


def _label(draw, centre, text: str, font, size, taken: list) -> None:
    """Text on a white patch, centred on its dimension line, kept inside the
    picture and off the labels already there (``taken``, which it adds to)."""
    x0, y0, x1, y1 = draw.textbbox((0, 0), text, font=font)
    tw, th = x1 - x0, y1 - y0
    x = min(max(centre[0] - tw / 2, 3), size[0] - tw - 3)
    y = min(max(centre[1] - th / 2, 3), size[1] - th - 3)
    for _ in range(6):  # move down past a label that is in the way
        hit = [b for b in taken if x < b[2] + 4 and b[0] < x + tw + 4 and y < b[3] + 2 and b[1] < y + th + 2]
        if not hit or max(b[3] for b in hit) + 4 + th > size[1] - 3:
            break
        y = max(b[3] for b in hit) + 4
    taken.append((x, y, x + tw, y + th))
    draw.rectangle([x - 3, y - 2, x + tw + 3, y + th + 2], fill=(255, 255, 255))
    draw.text((x - x0, y - y0), text, fill=INK, font=font)


def draw_dimensions(img: Image.Image, extents, points, right, true_up, to_px, k: float, font_px: int, units: str = "mm") -> None:
    """Draw the lines of ``extents`` on ``img``; ``to_px`` maps a 3D point to the picture, at ``k`` pixels per unit."""
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=font_px)
    width = max(1, round(font_px / 12))
    head = 0.75 * font_px
    lines, notes = dimension_lines(extents, points, right, true_up)
    taken: list[tuple[float, float, float, float]] = []
    for ln in lines:
        n = np.array([ln["normal"][0], -ln["normal"][1]])  # the picture's y runs down
        shift = n * (ln["out"] * k + GAP + ln["level"] * (font_px + STEP))
        a, b = to_px(ln["a"]), to_px(ln["b"])
        p, q = a + shift, b + shift
        for start, end in ((a, p), (b, q)):  # extension lines, from just off the edge to just past the line
            draw.line([tuple(start + n * 3), tuple(end + n * 5)], fill=INK, width=width)
        draw.line([tuple(p), tuple(q)], fill=INK, width=width)
        long = float(np.linalg.norm(q - p))
        t = (q - p) / max(long, 1e-9)
        across = np.array([-t[1], t[0]])
        text = f"{ln['text']} {units}"
        tw = draw.textlength(text, font=font)
        inside = long >= tw + 3 * head  # room for the arrows and the text between the extension lines
        for tip, back in ((p, t), (q, -t)):
            if not inside:  # arrows from outside, pointing in
                back = -back
                draw.line([tuple(tip), tuple(tip + back * 2 * head)], fill=INK, width=width)
            draw.polygon([tuple(tip), tuple(tip + back * head + across * head * 0.3), tuple(tip + back * head - across * head * 0.3)], fill=INK)
        _label(draw, (p + q) / 2 if inside else q + t * (2 * head + 6 + tw / 2), text, font, img.size, taken)
    for row, (text, after) in enumerate(notes):
        draw.text((8, img.size[1] - (len(notes) - row) * (font_px + 4) - 4), f"{text} {units} {after}", fill=INK, font=font)


def render(meshes: list[Mesh], extents: list[Extent], view_dir, size, margin: float = 0.06, units: str = "mm", **kwargs) -> Image.Image:
    """``cad_render.render`` with dimension lines for ``extents`` (none: the plain picture)."""
    if not extents:
        return cad_render.render(meshes, view_dir=view_dir, size=size, margin=margin, **kwargs)
    right, true_up, _ = basis(view_dir, kwargs.get("up", (0, 0, 1)))
    pts = np.vstack([m.vertices for m in meshes])
    u, v = pts @ right, pts @ true_up
    font_px = max(12, round(min(size) / 42))
    room = GAP + (len(extents) - 1) * (font_px + STEP) + 1.2 * font_px  # pixels kept free on every side
    k = min((size[0] * (1 - 2 * margin) - 2 * room) / max(u.max() - u.min(), 1e-9), (size[1] * (1 - 2 * margin) - 2 * room) / max(v.max() - v.min(), 1e-9))
    if k <= 0:
        raise ValueError(f"a picture of {size[0]} x {size[1]} is too small for its dimension lines")
    img = cad_render.render(meshes, view_dir=view_dir, size=size, margin=margin, scale=k, **kwargs)
    cu, cv = (u.min() + u.max()) / 2, (v.min() + v.max()) / 2

    def to_px(p):
        p = np.asarray(p, float)
        return np.array([(p @ right - cu) * k + size[0] / 2, size[1] / 2 - (p @ true_up - cv) * k])

    draw_dimensions(img, extents, pts, right, true_up, to_px, k, font_px, units)
    return img
