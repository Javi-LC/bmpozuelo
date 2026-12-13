"""Render estático de un balón panelado a partir de una esfera y luces virtuales."""

from itertools import combinations
from math import cos, sin, sqrt

import numpy as np
from PIL import Image


def unit(vectors):
    return vectors / np.linalg.norm(vectors, axis=-1, keepdims=True)


def panel_centres():
    phi = (1 + sqrt(5)) / 2
    corners = np.array(
        [
            coords
            for a in (-1, 1)
            for b in (-phi, phi)
            for coords in ((0, a, b), (a, b, 0), (b, 0, a))
        ]
    )
    faces = [
        corners[list(indices)].mean(axis=0)
        for indices in combinations(range(len(corners)), 3)
        if all(
            np.isclose(np.linalg.norm(corners[a] - corners[b]), 2)
            for a, b in combinations(indices, 2)
        )
    ]
    tilt, turn = 0.4, -0.31
    horizontal = np.array([[cos(turn), 0, sin(turn)], [0, 1, 0], [-sin(turn), 0, cos(turn)]])
    vertical = np.array([[1, 0, 0], [0, cos(tilt), -sin(tilt)], [0, sin(tilt), cos(tilt)]])
    return (unit(np.vstack((corners, faces))) @ horizontal @ vertical).astype(np.float32)


def render_ball(size=820):
    axis = 2 * (np.arange(size, dtype=np.float32) + 0.5) / size - 1
    x, y = np.meshgrid(axis, -axis)
    radius = np.hypot(x, y)
    z = np.sqrt(np.maximum(0, 1 - radius * radius))
    normals = np.stack((x, y, z), axis=-1)
    centres = panel_centres()
    nearest = np.full(x.shape, -2, dtype=np.float32)
    runner_up = nearest.copy()
    panel = np.zeros(x.shape, dtype=np.uint8)
    for index, (cx, cy, cz) in enumerate(centres):
        score = cx * x + cy * y + cz * z
        better = score > nearest
        runner_up = np.where(better, nearest, np.maximum(runner_up, score))
        nearest = np.maximum(nearest, score)
        panel[better] = index

    outer_arc = y + 0.75 * x + 0.56 * x * x - 0.35 * z
    inner_arc = y + 0.64 * x + 0.23 * x * x + 0.42 * z
    colour = np.full((*x.shape, 3), (243, 229, 213), dtype=np.float32)
    for curve, low, high, ink in (
        (outer_arc, 0.10, 0.43, (185, 30, 65)),
        (outer_arc, 0.49, 0.525, (132, 25, 55)),
        (inner_arc, -0.36, -0.13, (100, 19, 53)),
    ):
        coverage = np.clip(np.minimum(curve - low, high - curve) * 245 + 0.5, 0, 1)
        colour += (np.array(ink, dtype=np.float32) - colour) * coverage[..., None]
    panel_tone = 0.978 + (panel % 5).astype(np.float32) * 0.008
    seam = np.exp(-(((nearest - runner_up) / 0.0048) ** 2))
    light = np.maximum(normals @ unit(np.array([-0.56, 0.64, 0.65], np.float32)), 0)
    rim = np.maximum(normals @ unit(np.array([0.75, -0.13, 0.45], np.float32)), 0) ** 3
    grain = np.random.default_rng(4).standard_normal(x.shape, dtype=np.float32) * 0.016
    pebble = np.sin(165 * x + 36 * z) * np.sin(182 * y - 47 * z) * np.sin(123 * z)
    shading = (0.32 + 0.72 * light + grain + 0.035 * pebble) * (1 - 0.62 * seam)
    highlight = np.maximum(normals @ unit(np.array([-0.3, 0.34, 0.91], np.float32)), 0) ** 18
    rgb = colour * (shading * panel_tone)[..., None]
    rgb += rim[..., None] * np.array([43, 12, 31], np.float32)
    rgb += highlight[..., None] * np.array([36, 29, 21], np.float32)
    alpha = np.clip((0.993 - radius) * size / 1.8 + 0.5, 0, 1) * 255
    rgba = np.dstack((np.clip(rgb, 0, 255), alpha)).astype(np.uint8)
    return Image.fromarray(rgba)
