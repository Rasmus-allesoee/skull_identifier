"""Combine an image score with optional measurements. What is not given changes nothing.

Every input becomes a probability per species and the probabilities are multiplied. Skull
length is the first measurement. Others, such as find location, can join as further terms.
"""

import math
from statistics import mean

SPAN = (5.0, 1000.0)  # mm, from the smallest bats to large hoofed mammals
OUTLIER = 0.05  # chance that a stated length is wrong altogether
ERROR = dict(exact=0.03, rough=0.15)  # relative, one standard deviation
SHARPNESS = tuple(2.0**k for k in range(0, 9))
OTHER = "another mammal"  # everything that is known but not on the list, as one answer


def fit_lengths(lengths, labels):
    """Mean log length per species and one spread shared by all of them."""
    groups = {}
    for mm, label in zip(lengths, labels, strict=True):
        if not SPAN[0] <= mm <= SPAN[1]:
            raise ValueError("Length out of range")
        groups.setdefault(label, []).append(math.log(mm))
    freedom = sum(map(len, groups.values())) - len(groups)
    if freedom < 1:
        raise ValueError("Need repeated species")
    centres = {k: mean(v) for k, v in groups.items()}
    spread = math.sqrt(
        sum((x - centres[k]) ** 2 for k, v in groups.items() for x in v) / freedom
    )
    return dict(centres=centres, spread=spread)


def bell(gap, wide):
    """Height of a normal curve this far from its middle."""
    return math.exp(-((gap / wide) ** 2) / 2) / (wide * math.sqrt(2 * math.pi))


def length_terms(model, mm, how="exact"):
    """Likelihood of a stated length for each species. None when there is no length.

    An optional regional spread covers species whose size differs between populations.
    An optional own spread replaces the shared one for species known only roughly. An optional mix says how often
    a stated length is plain wrong, how often the skull is broken or young, how much shorter it then is and how loosely.
    """
    if mm is None:
        return None
    if not SPAN[0] <= mm <= SPAN[1]:
        raise ValueError("Length out of range")
    x, own = math.log(mm), model.get("own", {})
    odd, broken, short, loose = model.get("mix", (OUTLIER, 0.0, 0.0, 0.0))
    flat = odd / math.log(SPAN[1] / SPAN[0])
    terms = {}
    for k, c in model["centres"].items():
        spread = own.get(k, model["spread"])
        wide = math.hypot(spread, model.get("regional", 0), ERROR[how])
        terms[k] = flat + (1 - odd - broken) * bell(x - c, wide)
        if broken:
            terms[k] += broken * bell(x - c + short, math.hypot(wide, loose))
    return terms


def telling(model, ranked, least=0.1):
    """Two likely species that a ruler would tell apart, as ((name, mm), (name, mm)), or None.

    ranked holds (species, share), best first. The lengths must differ by one and a half times what one species varies.
    """
    centres, own = model["centres"], model.get("own", {})
    (first, _), *rest = ranked
    for name, share in rest:
        if share < least or first not in centres or name not in centres:
            continue
        spread = max(own.get(k, model["spread"]) for k in (first, name))
        if abs(centres[first] - centres[name]) > 2 * math.hypot(
            spread, model.get("regional", 0)
        ):
            return tuple((k, math.exp(centres[k])) for k in (first, name))
    return None


def level(ranked, limits, family):
    """The lowest rank that is sure enough, as (rank, name, share). ("unsure", None, 0) when not even the family is.

    ranked holds (species, share), and limits the least share for a species, a genus and a family.
    """
    for rank, least, group in zip(
        ("species", "genus", "family"),
        limits,
        (str, lambda k: k.split()[0], family),
        strict=True,
    ):
        shares = {}
        for k, share in ranked:
            shares[group(k)] = shares.get(group(k), 0) + share
        name = max(shares, key=shares.get)
        if shares[name] >= least:
            return rank, name, shares[name]
    return "unsure", None, 0.0


def posterior(scores, sharpness, *terms):
    """Species probabilities from image similarities and any available terms."""
    best = max(scores.values())
    weight = {k: math.exp(sharpness * (s - best)) for k, s in scores.items()}
    for term in terms:
        if term is not None:
            weight = {k: w * term[k] for k, w in weight.items()}
    total = sum(weight.values())
    return {k: w / total for k, w in weight.items()}


def guarded(first, second, few):
    """One set of similarities from two models of which the first must not judge the few.

    The few are names that hardly any finder photographed. The first model sees colour, which there tells the source of a photograph and
    not the species. Its best common name is made level with that of the second model, then the common names get the middle of both.
    """
    common = [k for k in second if k not in few and k != OTHER]
    shift = max(second[k] for k in common) - max(first[k] for k in common)
    return {k: v if k in few else (first[k] + shift + v) / 2 for k, v in second.items()}


def together(scores, sharpness):
    """One similarity for several species, so that their probabilities add up."""
    best = max(scores)
    return best + math.log(sum(math.exp(sharpness * (s - best)) for s in scores)) / sharpness


def extended(names, later, kept):
    """More names beside those of a finished layer, whose own scores stay as they are.

    A layer that learns many names at once draws the lines between the common ones less carefully. So the kept names
    speak with the first layer, and the later one only adds the others. It is moved so that the best kept name scores the same in both.
    """
    kept = set(kept)
    shift = max(names[k] for k in kept) - max(later[k] for k in kept)
    return {k: names[k] for k in names if k in kept} | {
        k: v + shift for k, v in later.items() if k not in kept
    }


def fit_sharpness(scores, labels):
    """How strongly similarity differences count, by likelihood on skulls left out."""

    def loss(sharpness):
        pairs = zip(scores, labels, strict=True)
        return -sum(math.log(max(posterior(s, sharpness)[k], 1e-12)) for s, k in pairs)

    return min(SHARPNESS, key=loss)
