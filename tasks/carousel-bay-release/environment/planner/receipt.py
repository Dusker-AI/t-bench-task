"""Read clearance digits with a small offline handwriting exemplar bank."""

from functools import cache
from pathlib import Path

import numpy as np

from .receipt_geometry import clearance_patches


@cache
def prototype_bank(path):
    with np.load(path) as seed:
        return seed["templates"], seed["labels"]


def read_clearance(path, bank=None):
    if bank is None:
        bank = Path(__file__).with_name("glyph-bank.npz")
    templates, labels = prototype_bank(bank)
    return decode_glyphs(clearance_patches(path), templates, labels)


def decode_glyphs(patches, templates, labels):
    areas = np.count_nonzero(templates, axis=(1, 2))
    code = []
    for patch in patches:
        normalized = np.pad(patch, 2)
        best = np.full(len(templates), -1.0)
        ink = np.count_nonzero(patch)
        for dy in range(5):
            for dx in range(5):
                cropped = normalized[dy:dy+34, dx:dx+34]
                overlap = np.count_nonzero(templates & cropped, axis=(1, 2))
                best = np.maximum(best, 2 * overlap / (ink + areas))
        code.append(str(labels[int(np.argmax(best))]))
    return "".join(code)
