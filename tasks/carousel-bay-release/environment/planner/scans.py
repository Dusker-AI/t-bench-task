"""Read physical evidence without deciding the release desk's authority."""

from pathlib import Path

import numpy as np
from PIL import Image

from .holds import read_card
from .receipt import decode_glyphs, prototype_bank
from .receipt_geometry import glyph_mask


def isolated_pins(path):
    with Image.open(path) as scan:
        return set(read_card(scan))


def receipt_rows(path, bank=None):
    with Image.open(path) as source:
        image = source.convert("RGB")
    rgb = np.asarray(image).astype(np.int16)
    red, green, blue = (rgb[..., index] for index in range(3))
    rows, _ = np.where((red - green > 64) & (red - blue > 69))
    filled_y = 135 if rows.mean() < 200 else 260
    if bank is None:
        bank = prototype_bank(Path(__file__).with_name("glyph-bank.npz"))
    result = {}
    for center in (135, 260):
        glyphs = [glyph_mask(image.crop((145 + 128 * i, center - 55,
                                       145 + 128 * i + 110, center + 55))) for i in range(5)]
        result["filled" if center == filled_y else "hollow"] = decode_glyphs(glyphs, *bank)
    return result
