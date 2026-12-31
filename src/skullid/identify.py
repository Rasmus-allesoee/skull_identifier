"""Name one skull from photographs taken from below, from above or from the side.

Told where the skull was found, the model names more than 700 mammals of the world, and only a genus or a family when it is not sure. Without
a place it keeps to the northern list it was confirmed on.

The model file holds the fitted recipe: centre, matrix, directions, how sharply similarities
differ, and how well the best name must fit to count as listed. A species may have one
direction per side, whose shares add up, so nobody has to say which side a photograph shows. The
file may also know species off the list, which only ever answer together as another mammal.
Length is optional and only used when the file carries skull lengths.

A file may hold two members, each with an encoder of its own. They look at the same photograph in their own way
and answer together, but the first has no say about the few names that hardly any finder photographed.

A file may hold a later layer that adds names to those of the first one. It only speaks when a place opens the whole list.

A file may ask for a second opinion on where the skull is. If the two places differ, both are looked at and count as half a photograph each.
"""

import json
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from skullid import worlds
from skullid.chip import ChipEncoder, files
from skullid.crop import Masker, around, closeups, overlap, propose
from skullid.encoders import SPECS, Encoder
from skullid.evidence import (
    OTHER,
    extended,
    guarded,
    length_terms,
    level,
    posterior,
    telling,
    together,
)
from skullid.looks import Look, outline, usable
from skullid.outline import quickest
from skullid.species import common, family, world

MODEL = Path("runs/models/world-pair.npz")
WEIGHTS = Path("runs/weights")  # one file per encoder, named after it
ENCODER = "bioclip2"
ARRAYS = ("centre", "matrix", "names", "directions")
# From a trained layer, which side a direction describes, and a second layer for close relatives.
OPTIONAL = ("offsets", "sides", "within", "within_offsets", "group", "blend")
# A second layer on the same encoder that only adds names, see evidence.extended.
LATER = tuple(f"later_{k}" for k in (*ARRAYS, "offsets", "sides", "blend"))


def save(path, fitted, encoder=ENCODER, **settings):
    """One file with the arrays and a readable settings record, tied to one encoder."""
    path.parent.mkdir(parents=True, exist_ok=True)
    arrays = {k: np.asarray(fitted[k]) for k in ARRAYS + OPTIONAL + LATER if k in fitted}
    for k in ("names", "sides", "later_names", "later_sides"):
        if k in arrays:
            arrays[k] = arrays[k].astype(str)
    settings = settings | dict(encoder=encoder, encoder_sha=SPECS[encoder].sha)
    np.savez_compressed(path, settings=json.dumps(settings, sort_keys=True), **arrays)


def save_pair(path, first, second, **settings):
    """Two saved models as one file. settings holds the few and everything about the answer they give together."""
    arrays, members = {}, []
    for i, member in enumerate((first, second)):
        fitted, how = load(member)
        arrays |= {f"{i}.{k}": v for k, v in fitted.items()}
        members.append(how)
    settings = json.dumps(settings | dict(members=members), sort_keys=True)
    np.savez_compressed(path, settings=settings, **arrays)


def load(path=MODEL):
    with np.load(path, allow_pickle=False) as stored:
        settings = json.loads(str(stored["settings"]))
        parts = [
            {k: stored[start + k] for k in ARRAYS + OPTIONAL + LATER if start + k in stored}
            for start in (
                [f"{i}." for i in range(len(settings["members"]))]
                if "members" in settings
                else [""]
            )
        ]
    for how in settings.get("members", [settings]):
        known = SPECS.get(how["encoder"])
        if known is None or how["encoder_sha"] != known.sha:
            raise ValueError("Model was fitted on another encoder")
    return (paired(parts) if "members" in settings else parts[0]), settings


def paired(parts):
    """What answer() expects of two fitted models that answer together."""
    return dict(names=parts[0]["names"], members=parts)


def weights_of(settings):
    """Where the encoder of a model is kept."""
    return WEIGHTS / f"{settings['encoder']}.onnx"


@dataclass
class Answer:
    species: list  # (scientific name, share), best first
    families: list  # (family, share), best first
    listed: bool  # False when no listed species fits well
    fit: float
    used_length: bool
    other: float = 0.0  # share of all known species off the list together
    sides: tuple = ()  # the side each photograph seems to show, when the file knows sides
    ruler: tuple = None  # two likely species of different size, when no length was given
    place: str = ""  # where the skull was found, when that was told
    sure_of: tuple = ()  # (rank, name, share), the lowest rank that is sure enough, when the place was told

    def text(self, top=3):
        lines = []
        if self.sure_of:
            rank, name, share = self.sure_of
            if rank == "species":
                lines.append(f"{common(name).capitalize()} ({name}), {share:.0%} sure.")
            elif rank == "unsure":
                lines.append("Not sure, not even of the family. The closest are:")
            else:
                lines.append(f"Only sure of the {rank}: {name}, {share:.0%}. The closest are:")
        elif self.other > self.species[0][1]:
            lines.append(
                f"{self.other:4.0%}  {OTHER} that is not on the list. The closest are:"
            )
        elif not self.listed:
            lines.append("No listed species fits well. The closest are:")
        lines += [f"{share:4.0%}  {common(k)} ({k})" for k, share in self.species[:top]]
        name, share = self.families[0]
        lines.append(f"Family: {name}, {share:.0%}")
        if self.ruler:
            sizes = " and ".join(f"{common(k)} about {mm:.0f} mm" for k, mm in self.ruler)
            lines.append(f"Measuring the skull would help: {sizes}. Use --length.")
        return "\n".join(lines)


def fit_of(scores, settings):
    """How well the best name fits: its similarity, or its lead over the runner-up."""
    top = np.sort(scores)
    return float(top[-1] - top[-2] if settings.get("refusal") == "gap" else top[-1])


def by_name(fitted, settings, vector, wide=False):
    """One similarity per listed name and one for all others, and the side that seems to be shown.

    wide lets every mammal of the world list answer under its name of today, and nothing else.
    """
    scores = worlds.scores(fitted, np.asarray(vector)[None])[0]
    blend, outside = (
        float(fitted.get("blend", settings["sharpness"])),
        set(settings.get("outside", ())),
    )
    names, seen = {}, {}
    sides = fitted.get("sides", [""] * len(scores))
    for k, side, v in zip(
        map(str, fitted["names"]), map(str, sides), map(float, scores), strict=True
    ):
        if not wide:
            names.setdefault(OTHER if k in outside else k, []).append(v)
        elif k in world():
            names.setdefault(world()[k][0], []).append(v)
        seen.setdefault(side, []).append(v)
    side = max(seen, key=lambda k: together(seen[k], blend))
    return {k: together(v, blend) for k, v in names.items()}, side


def all_names(fitted, settings, vector, wide=False, kept=()):
    """by_name, with the names that a later layer adds when every mammal may answer."""
    names, side = by_name(fitted, settings, vector, wide)
    if wide and "later_names" in fitted:
        later = {k: fitted[f"later_{k}"] for k in (*ARRAYS, "offsets", "sides", "blend")}
        names = extended(names, by_name(later, settings, vector, wide)[0], kept)
    return names, side


def seen(fitted, settings, vector, wide=False):
    """all_names, for one model or for two that answer together. Then vector holds one row per member."""
    kept = settings["world"].get("kept", ()) if wide else ()
    if "members" not in fitted:
        return all_names(fitted, settings, vector, wide, kept)
    (first, _), (second, side) = (
        all_names(f, s, v, wide, kept)
        for f, s, v in zip(fitted["members"], settings["members"], vector, strict=True)
    )
    few = settings["world"]["few"] if wide else settings["few"]
    return guarded(first, second, set(few)), side


def answer(fitted, settings, vectors, mm=None, how="exact", spot=None, photo=None):
    """Turn the image vectors of one skull, and a length if there is one, into ranked names.

    vectors is one vector or a list with one per photograph. Several are averaged as similarities.
    Together they are more certain than one, though less than independent photographs would be.
    With two members every photograph has two vectors.
    photo says which photograph each vector is of, when some were looked at in two places.

    spot is a skullid.place.Spot. With it all mammals the model knows may answer, weighed by how likely each is there.
    """
    wide = spot is not None
    if wide and "world" not in settings:
        raise ValueError("This model only knows its northern list and has no use for a place")
    x = np.asarray(vectors, float)
    x = x.reshape(-1, *([len(fitted["members"])] if "members" in fitted else []), x.shape[-1])
    found = [seen(fitted, settings, v, wide) for v in x]
    photo = np.arange(len(found)) if photo is None else np.asarray(photo)
    photos = [np.flatnonzero(photo == p) for p in np.unique(photo)]
    named = {
        k: float(np.mean([np.mean([found[i][0][k] for i in some]) for some in photos]))
        for k in found[0][0]
    }
    best = fit_of(np.array([s for k, s in named.items() if k != OTHER]), settings)
    if OTHER in named:
        named[OTHER] += settings.get("margin", 0.0)
    lengths = settings["world"]["lengths"] if wide else settings.get("lengths")
    terms = length_terms(lengths, mm, how) if lengths and mm is not None else None
    sharp = settings["sharpness"] * len(photos) ** settings.get("agreement", 0.0)
    share = posterior(named, sharp, terms, spot.likely if wide else None)
    other = share.pop(OTHER, 0.0)
    ranked = sorted(share.items(), key=lambda item: (-item[1], item[0]))
    kin = {}
    for k, part in ranked:
        kin[family(k, wide)] = kin.get(family(k, wide), 0) + part
    return Answer(
        species=ranked,
        families=sorted(kin.items(), key=lambda item: (-item[1], item[0])),
        listed=best >= settings["threshold"] and other <= ranked[0][1],
        fit=best,
        used_length=terms is not None,
        other=other,
        sides=tuple(found[some[0]][1] for some in photos if found[some[0]][1]),
        ruler=telling(lengths, ranked) if lengths and terms is None else None,
        place=spot.text if wide else "",
        sure_of=level(ranked, settings["world"]["limits"], lambda k: family(k, True))
        if wide
        else (),
    )


def looked(encode, settings, crop, alpha=None):
    """What one encoder makes of a crop, as its model asks for it."""
    if settings.get("ways"):
        cut, found = alpha is not None, {}
        for alone in {w == "alone" and cut for w in settings["ways"]}:
            whole, *ends = (
                encode(im) for im in Look(alone, settings.get("grey", False))(crop, alpha)
            )
            found[alone] = worlds.blend(whole, ends)
        return worlds.unit(sum(found[w == "alone" and cut] for w in settings["ways"]))
    whole = encode(crop)
    if not settings.get("close"):
        return whole
    return worlds.blend(whole, [encode(im) for im in closeups(crop)])


class Identifier:
    """Load once, then name as many skulls as needed."""

    def __init__(self, model=MODEL, weights=None, threads=None, device=None):
        """device is where the outline is drawn and the encoders run, by default the quickest this computer has.

        The encoders need their files for a graphics chip there, see chip.py. Without them, or with weights named, they stay on the processor.
        """
        threads = threads or (3 if (os.cpu_count() or 1) <= 8 else 10)
        self.device = device or quickest()
        self.fitted, self.settings = load(model)
        self.members = self.settings.get("members", [self.settings])
        weights = (
            weights if isinstance(weights, (list, tuple)) else [weights] * len(self.members)
        )
        self.encoders, held = [], {}
        for how, w in zip(self.members, weights, strict=True):
            path = Path(w or weights_of(how))
            if (
                self.device != "cpu"
                and path == weights_of(how)
                and files(how["encoder"], WEIGHTS)
            ):
                self.encoders.append(ChipEncoder(how["encoder"], WEIGHTS, self.device))
                continue
            if path not in held:  # two members may look in their own way through one encoder
                held[path] = Encoder(how["encoder"], path, threads)
            self.encoders.append(held[path])
        self.masker, self.cutters = None, {}

    def places(self, im):
        """Where the skull may be. One box, or two when the model file asks for a second opinion and it differs.

        The second model is wrong less often, so its box comes first then.
        """
        self.masker = self.masker or Masker()
        box, least = propose(im, self.masker), self.settings.get("second_box")
        if not least:
            return [box]
        other = around(self.cut(im, whole=True), im.size)
        return [box] if other is None or overlap(box, other) >= least else [other, box]

    def crop(self, im, box=None):
        """The stated box, or the likeliest place of the skull."""
        im = ImageOps.exif_transpose(im).convert("RGB")
        box = self.places(im)[0] if box is None else box
        x0, y0, x1, y1 = box
        if not (0 <= x0 < x1 <= im.width and 0 <= y0 < y1 <= im.height):
            raise ValueError("The box lies outside the photograph")
        return im.crop(box), list(box)

    def cut(self, crop, whole=False):
        """Outline of the main object at no more than 640 pixels, as the teachers have it.

        A graphics chip draws it at full size in less than a second. For a processor the model file may name another
        outline model and size, one for whole photographs and one for crops of the skull.
        """
        from skullid.outline import LONG, Outliner

        some = self.settings.get("outlines", {}).get("whole" if whole else "skull")
        if some is None or self.device != "cpu":
            some = self.members[0]["cutter"], LONG
        name, long = some
        if name not in self.cutters:
            self.cutters[name] = Outliner(name, self.device, light=True)
        small = crop.copy()
        small.thumbnail((1024, 1024))
        alpha = self.cutters[name](small, long)
        small.thumbnail((640, 640))
        return alpha.resize(small.size, Image.Resampling.BOX)

    def outline(self, crop):
        """The skull's outline, or None when it cannot be trusted."""
        alpha = self.cut(crop)
        return alpha if usable(outline(alpha)) else None

    def vector(self, crop):
        """The whole skull, joined with close-ups of both ends when the recipe asks for them.

        A model may look twice, at the photograph and at the skull cut out of it, and add up what it sees.
        Two members give one row each.
        """
        alpha = self.outline(crop) if any(how.get("ways") for how in self.members) else None
        rows = [
            looked(encode, how, crop, alpha)
            for encode, how in zip(self.encoders, self.members, strict=True)
        ]
        return np.stack(rows) if "members" in self.settings else rows[0]

    def __call__(self, paths, box=None, mm=None, how="exact", spot=None):
        """Name the one skull shown in one or more photographs. Returns the answer and the boxes looked at in each photograph."""
        paths = [paths] if isinstance(paths, (str, Path)) else list(paths)
        if box is not None and len(paths) > 1:
            raise ValueError("A box needs a single photograph")
        vectors, boxes, photo = [], [], []
        for n, path in enumerate(paths):
            with Image.open(path) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
            boxes.append([list(box)] if box is not None else self.places(im))
            for place in boxes[-1]:
                vectors.append(self.vector(self.crop(im, place)[0]))
                photo.append(n)
        return answer(self.fitted, self.settings, vectors, mm, how, spot, photo), boxes
