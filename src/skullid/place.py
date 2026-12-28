"""How likely each species is where a skull was found, as one more factor beside the photograph.

The table comes from open sighting records in GBIF and from bone finds, per square of 0.7 degrees and per country or state, see experiments/E019-breadth. It is
mild on purpose. A species that nobody ever saw nearby still counts a little, since skulls are bought, inherited and carried home.
Nothing leaves the computer. The place is looked up in tables that ship with the model.
"""

import difflib
import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

TABLE = Path("runs/models/places.npz")
NUMBER = r"[-+]?\d+(?:\.\d+)?"


@dataclass
class Spot:
    """A place that was understood. likely holds one number per name, the best one being 1."""

    text: str
    likely: dict


def packed(x, scale=20.0):
    """Shares as one byte each. The best is 255, and every step down is a twentieth of a power of e."""
    x = np.asarray(x, float)
    x = np.log((x / x.max(1, keepdims=True)).clip(1e-12))
    return np.clip(np.round(255 + scale * x), 0, 255).astype(np.uint8)


def opened(x, scale=20.0):
    return np.where(x > 0, np.exp((x.astype(float) - 255) / scale), 0.0)


def coordinates(text):
    """(latitude, longitude) from words such as "56.15, 10.2", or None."""
    found = re.fullmatch(rf"\s*({NUMBER})\s*[,; ]\s*({NUMBER})\s*", text)
    if not found:
        return None
    lat, lon = float(found[1]), float(found[2])
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Coordinates are latitude and longitude, such as 56.15,10.2")
    return lat, lon


def of_photograph(path):
    """(latitude, longitude) that a phone wrote into the file, or None."""
    from PIL import Image

    with Image.open(path) as im:
        gps = im.getexif().get_ifd(0x8825)
    try:
        lat, lon = (sum(float(v) / 60**i for i, v in enumerate(gps[k])) for k in (2, 4))
        lat, lon = lat * (-1 if gps[1] == "S" else 1), lon * (-1 if gps[3] == "W" else 1)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None
    return (lat, lon) if (lat or lon) and abs(lat) <= 90 and abs(lon) <= 180 else None


class Places:
    """The table of one model file."""

    def __init__(self, path=TABLE):
        with np.load(path, allow_pickle=False) as z:
            held = {k: z[k] for k in z}
        self.settings = json.loads(str(held["settings"]))
        self.names = [str(k) for k in held["names"]]
        self.rows, self.index = held["rows"], held["index"]
        self.areas = {
            str(k): i for k, i in zip(held["area_names"], held["area_rows"], strict=True)
        }
        self.area_rows, self.titles = held["areas"], [str(k) for k in held["area_titles"]]
        self.towns = held["town_names"], held["town_lat"], held["town_lon"], held["town_in"]

    def _likely(self, row):
        power, floor = self.settings["power"], self.settings["floor"]
        x = opened(row) ** power
        return dict(zip(self.names, (floor + (1 - floor) * x).tolist(), strict=True))

    def at(self, lat, lon, text=None):
        """The square around a point. None when nobody recorded mammals anywhere near it."""
        height, width = self.index.shape
        y = min(int((90 - lat) * height / 180), height - 1)
        x = int((lon + 180) * width / 360) % width
        row = self.index[y, x]
        return (
            None
            if row < 0
            else Spot(text or f"{lat:.2f}, {lon:.2f}", self._likely(self.rows[row]))
        )

    def find(self, text):
        """A country, a state, a town or coordinates. Countries come first, then states, then the largest town of that name."""
        point = coordinates(text)
        if point:
            return self.at(*point)
        key = text.strip().casefold()
        if key in self.areas:
            i = self.areas[key]
            return Spot(self.titles[i], self._likely(self.area_rows[i]))
        names, lat, lon, country = self.towns
        town, _, where = (v.strip() for v in key.partition(","))
        hits = [
            i
            for i in np.flatnonzero(names == town)
            if not where or where in str(country[i]).casefold()
        ]
        if hits:  # sorted by size
            i = hits[0]
            return self.at(float(lat[i]), float(lon[i]), f"{town.title()}, {country[i]}")
        close = difflib.get_close_matches(key, [*self.areas, *map(str, names)], 3)
        hint = f" Did you mean {' or '.join(c.title() for c in close)}?" if close else ""
        raise ValueError(
            f"No place called {text}.{hint} Coordinates such as 56.15,10.2 always work."
        )
