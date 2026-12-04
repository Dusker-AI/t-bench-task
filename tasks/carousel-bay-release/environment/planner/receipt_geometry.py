"""Crop the five glyphs on the witnessed row of a clearance slip."""

import numpy as np
from PIL import Image


def glyph_mask(image):
    luminance = np.asarray(image.convert("L"))
    rows, cols = np.where(luminance < 115)
    if not len(rows):
        raise ValueError("empty clearance glyph")
    crop = image.convert("L").crop(
        (int(cols.min()), int(rows.min()), int(cols.max()) + 1, int(rows.max()) + 1)
    )
    # Fit into a common shape while preserving the written aspect ratio.
    crop.thumbnail((29, 29), Image.Resampling.LANCZOS)
    if max(crop.size) < 29:
        ratio = 29 / max(crop.size)
        crop = crop.resize(tuple(max(1, round(size * ratio)) for size in crop.size), Image.Resampling.LANCZOS)
    tile = Image.new("L", (34, 34), 255)
    tile.paste(crop, ((34 - crop.width) // 2, (34 - crop.height) // 2))
    return np.asarray(tile) < 155


def clearance_patches(path):
    with Image.open(path) as img:
        sheet = img.convert("RGB")
    rgb = np.asarray(sheet).astype(np.int16)
    red, green, blue = (rgb[:, :, channel] for channel in range(3))
    y, x = np.where((red - green > 64) & (red - blue > 69))
    if not len(x):
        raise ValueError("clearance slip has no witnessed row")
    y = round(float(y.mean()))
    return [
        glyph_mask(sheet.crop((145 + 128 * i, y - 55, 145 + 128 * i + 110, y + 55)))
        for i in range(5)
    ]
