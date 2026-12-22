"""Name the skull in one photograph taken from below. Needs no benchmark data.

The model file holds the fitted recipe: centre, matrix, one direction per species, how
sharply similarities differ, and how well the best name must fit to count as listed.
Length is optional and only used when the file carries skull lengths.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from skullid import worlds
from skullid.crop import Masker, closeups, propose
from skullid.encoders import SPECS, Encoder
from skullid.evidence import length_terms, posterior
from skullid.species import common, family

MODEL = Path("runs/models/north-30.npz")
WEIGHTS = Path("runs/weights/bioclip2.onnx")
ENCODER = "bioclip2"
ARRAYS = ("centre", "matrix", "names", "directions")


def save(path, fitted, **settings):
    """One file with the arrays and a readable settings record."""
    path.parent.mkdir(parents=True, exist_ok=True)
    arrays = {k: np.asarray(fitted[k]) for k in ARRAYS}
    arrays["names"] = arrays["names"].astype(str)
    settings = settings | dict(encoder=ENCODER, encoder_sha=SPECS[ENCODER].sha)
    np.savez_compressed(path, settings=json.dumps(settings, sort_keys=True), **arrays)


def load(path=MODEL):
    with np.load(path, allow_pickle=False) as stored:
        fitted = {k: stored[k] for k in ARRAYS}
        settings = json.loads(str(stored["settings"]))
    if settings["encoder_sha"] != SPECS[ENCODER].sha:
        raise ValueError("Model was fitted on another encoder")
    return fitted, settings


@dataclass
class Answer:
    species: list  # (scientific name, share), best first
    families: list  # (family, share), best first
    listed: bool  # False when no listed species fits well
    fit: float
    used_length: bool

    def text(self, top=3):
        lines = []
        if not self.listed:
            lines.append("No listed species fits well. The closest are:")
        lines += [f"{share:4.0%}  {common(k)} ({k})" for k, share in self.species[:top]]
        name, share = self.families[0]
        lines.append(f"Family: {name}, {share:.0%}")
        return "\n".join(lines)


def fit_of(scores, settings):
    """How well the best name fits: its similarity, or its lead over the runner-up."""
    top = np.sort(scores)
    return float(top[-1] - top[-2] if settings.get("refusal") == "gap" else top[-1])


def answer(fitted, settings, vector, mm=None, how="exact"):
    """Turn one image vector, and a length if there is one, into ranked names."""
    scores = worlds.scores(fitted, np.asarray(vector)[None])[0]
    named = dict(zip(map(str, fitted["names"]), map(float, scores), strict=True))
    lengths = settings.get("lengths")
    terms = length_terms(lengths, mm, how) if lengths and mm is not None else None
    found = posterior(named, settings["sharpness"], terms)
    ranked = sorted(found.items(), key=lambda item: (-item[1], item[0]))
    kin = {}
    for k, share in ranked:
        kin[family(k)] = kin.get(family(k), 0) + share
    best = fit_of(scores, settings)
    return Answer(
        species=ranked,
        families=sorted(kin.items(), key=lambda item: (-item[1], item[0])),
        listed=best >= settings["threshold"],
        fit=best,
        used_length=terms is not None,
    )


class Identifier:
    """Load once, then name as many photographs as needed."""

    def __init__(self, model=MODEL, weights=WEIGHTS, threads=3):
        self.fitted, self.settings = load(model)
        self.encode, self.masker = Encoder(ENCODER, weights, threads), None

    def crop(self, im, box=None):
        """The stated box, or the object that stands out most."""
        im = ImageOps.exif_transpose(im).convert("RGB")
        if box is None:
            self.masker = self.masker or Masker()
            box = propose(im, self.masker)
        x0, y0, x1, y1 = box
        if not (0 <= x0 < x1 <= im.width and 0 <= y0 < y1 <= im.height):
            raise ValueError("The box lies outside the photograph")
        return im.crop(box), list(box)

    def vector(self, crop):
        """The whole skull, joined with close-ups of both ends when the recipe asks for them."""
        whole = self.encode(crop)
        if not self.settings.get("close"):
            return whole
        return worlds.blend(whole, [self.encode(im) for im in closeups(crop)])

    def __call__(self, path, box=None, mm=None, how="exact"):
        with Image.open(path) as im:
            crop, box = self.crop(im, box)
        return answer(self.fitted, self.settings, self.vector(crop), mm, how), box
