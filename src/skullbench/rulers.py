"""Measure skulls from the ruler or grid paper in museum photographs."""

import numpy as np
from PIL import Image

THIN = 0.03  # slices thinner than this share of the widest one are threads, not skull


def period(line, low, high):
    """Dominant period of a brightness profile in pixels, and its peak over the mean."""
    line = np.asarray(line, dtype=float)
    smooth = np.convolve(np.pad(line, 40, "edge"), np.ones(81) / 81, "same")[40:-40]
    n = 1 << 16
    power = np.abs(np.fft.rfft((line - smooth) * np.hanning(len(line)), n)) ** 2
    f = np.fft.rfftfreq(n)
    band = (f > 1 / high) & (f < 1 / low)
    best = np.flatnonzero(band)[power[band].argmax()]
    return 1 / f[best], power[best] / power[band].mean()


def ruler(gray):
    """Millimetre in pixels from the ruler along the top edge."""
    found = []
    for y in range(2, int(gray.shape[0] * 0.12), 8):
        line = gray[y : y + 3].mean(0)
        if np.ptp(line) >= 60:
            found.append(period(line, 5, 45)[::-1])
    return max(found)[::-1] if found else (None, 0)


def grid(gray, low, high, harmonics=4):
    """Centimetre in pixels: the spacing whose first harmonics are strong along both axes."""
    spacing = np.arange(low, high, 0.1)
    score = np.zeros(len(spacing))
    for line in (np.median(gray, 0), np.median(gray, 1)):
        smooth = np.convolve(np.pad(line, 60, "edge"), np.ones(121) / 121, "same")[60:-60]
        signal = (line - smooth).clip(-20, 20) * np.hanning(len(line))
        n = np.arange(len(line))
        for k in range(1, harmonics + 1):
            wave = np.exp(-2j * np.pi * k * n[:, None] / spacing[None])
            power = np.abs(signal @ wave)
            score += power / power.mean()
    return float(spacing[score.argmax()])


def parts(mask, keep=0.1):
    """Drop connected pieces smaller than a tenth of the largest, such as jaw tips."""
    small = mask.copy()
    small.thumbnail((400, 400), Image.Resampling.NEAREST)
    on = np.asarray(small) > 127
    label, sizes = np.zeros(on.shape, dtype=int), [0]
    for start in zip(*np.nonzero(on), strict=True):
        if label[start]:
            continue
        label[start], stack, n = len(sizes), [start], 0
        while stack:
            y, x = stack.pop()
            n += 1
            for v, u in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                inside = 0 <= v < on.shape[0] and 0 <= u < on.shape[1]
                if inside and on[v, u] and not label[v, u]:
                    label[v, u] = len(sizes)
                    stack.append((v, u))
        sizes.append(n)
    good = np.array(sizes) >= keep * max(sizes)
    good[0] = False
    return good[label], mask.width / small.width


def extent(mask):
    """Length in mask pixels along the long axis, without slices thinner than THIN."""
    on, scale = parts(mask)
    ys, xs = np.nonzero(on)
    points = np.c_[xs, ys].astype(float)
    axis = np.linalg.eigh(np.cov((points - points.mean(0)).T))[1][:, 1]
    along = points @ axis
    slices = np.bincount(np.floor(along - along.min()).astype(int))
    thick = np.flatnonzero(slices >= THIN * slices.max())
    return float(thick[-1] - thick[0] + 1) * scale
