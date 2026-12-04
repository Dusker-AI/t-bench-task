"""Register the three locator marks and extract each collar's neighborhood."""

import numpy as np
from PIL import Image


def collar_patches(path):
    with Image.open(path) as source:
        image = np.asarray(source.convert("RGB")).astype(np.int16)
    r, g, b = (image[..., channel] for channel in range(3))
    masks = [
        (b - r > 48) & (b - g > 30),
        (g - r > 48) & (g - b > 20),
        (r - g > 58) & (r - b > 58),
    ]
    locators = []
    for mask in masks:
        y, x = np.where(mask)
        if not len(x):
            raise ValueError("unreadable locator")
        locators.append(np.array([x.mean(), y.mean()]))
    origin, right, bottom_right = locators
    column = (right - origin) / 6
    row = (bottom_right - right) / 2
    lum = (image[..., 0] * 0.299 + image[..., 1] * 0.587 + image[..., 2] * 0.114)
    offsets = np.arange(-87, 88)
    u, v = np.meshgrid(offsets, offsets)
    points = (u[:, :, None] * column / 160 + v[:, :, None] * row / 180)
    patches = {}
    for pin in range(1, 13):
        column_index, row_index = divmod(pin - 1, 2)
        center = origin + (column_index + 0.5) * column + (row_index + 0.5) * row
        xy = np.rint(points + center).astype(int)
        x = np.clip(xy[..., 0], 0, image.shape[1] - 1)
        y = np.clip(xy[..., 1], 0, image.shape[0] - 1)
        patches[f"J{pin:02d}"] = lum[y, x]
    return patches
