"""Read current isolations from three landmarks and the signed collar markings."""

import math

import numpy as np
from PIL import Image

PINS = tuple(f"J{i:02d}" for i in range(1, 13))


def position(pin):
    row = (pin - 1) % 2
    col = (pin - 1) // 2
    return 200 + 160 * col, 190 + 180 * row


def read_card(image):
    data = np.asarray(image.convert("RGB")).astype(np.int16)
    red, green, blue = (data[:, :, index] for index in range(3))
    masks = [
        (blue - red > 53) & (blue - green > 35),
        (green - red > 54) & (green - blue > 24),
        (red - green > 68) & (red - blue > 65),
    ]
    anchors = []
    for mask in masks:
        rows, cols = np.where(mask)
        if len(rows) < 40:
            raise ValueError("could not read an orientation mark")
        anchors.append(np.array([cols.mean(), rows.mean()]))

    origin = anchors[0]
    pitch = (anchors[1] - origin) / 960
    height = (anchors[2] - anchors[1]) / 360
    axis = np.stack((pitch, height), axis=1)
    mid = np.rint(origin + axis @ np.array([480, 180])).astype(int)
    field_is_dark = np.median(data[mid[1]-3:mid[1]+4, mid[0]-3:mid[0]+4]) < 120
    ink = data.min(axis=2) > 175 if field_is_dark else data.max(axis=2) < 95
    result = []
    for pin, flag in enumerate(PINS, 1):
        x, y = position(pin)
        center = origin + axis @ np.array([x - 120, y - 100])

        def hits(coordinates):
            points = np.rint(np.asarray(coordinates) @ axis.T + center).astype(int)
            return ink[points[:, 1], points[:, 0]]

        def stroke(slope):
            densities = []
            for angle in slope:
                dx, dy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
                left = np.array([(dx*t, dy*t) for t in range(-29, -9)])
                right = -left
                density = []
                for arm in (left, right):
                    envelope = np.stack([hits(arm + (x, y)) for x in (-3, 0, 3) for y in (-3, 0, 3)])
                    density.append(np.sum(np.any(envelope, axis=0)))
                densities.append(min(density))
            return max(densities)

        if stroke(range(25, 65, 4)) < 13 or stroke(range(-65, -25, 4)) < 13:
            continue
        cancellation = 0
        for angle in range(0, 360, 6):
            ray = [(math.cos(math.radians(angle))*r, math.sin(math.radians(angle))*r) for r in range(45, 85)]
            cancellation += int(np.any(hits(ray)))
        if cancellation < 40:
            result.append(flag)
    return result
