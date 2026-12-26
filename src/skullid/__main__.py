"""python -m skullid PHOTO... names one skull seen from below, from above or from the side."""

import argparse
import sys
from pathlib import Path

from skullid.identify import MODEL, Identifier, load, weights_of


def arguments(argv=None):
    p = argparse.ArgumentParser(prog="python -m skullid", description=__doc__)
    p.add_argument(
        "photos",
        type=Path,
        nargs="+",
        metavar="PHOTO",
        help="one or more photographs of the same skull. Different sides help most",
    )
    p.add_argument(
        "--box",
        help="skull as left,top,right,bottom in pixels, found automatically. One photo only",
    )
    p.add_argument(
        "--length",
        type=float,
        help="skull length in mm from the front teeth to the back. Leave it out when unsure",
    )
    p.add_argument("--rough", action="store_true", help="the length is only a guess")
    p.add_argument("--top", type=int, default=3, help="how many species to list")
    p.add_argument("--save-crop", type=Path, help="write the part of the photo that was used")
    p.add_argument("--model", type=Path, default=MODEL)
    p.add_argument(
        "--weights", type=Path, nargs="+", help="the encoders, found by the names in the model"
    )
    args = p.parse_args(argv)
    if args.box:
        try:
            args.box = [int(v) for v in args.box.split(",")]
        except ValueError:
            args.box = []
        if len(args.box) != 4:
            p.error("--box needs four whole numbers, such as 120,80,900,640")
    if len(args.photos) > 1 and (args.box or args.save_crop):
        p.error("--box and --save-crop work with one photograph")
    for path in (*args.photos, args.model):
        if not path.exists():
            p.error(f"{path} is missing")
    if args.weights is None:
        settings = load(args.model)[1]
        args.weights = [weights_of(how) for how in settings.get("members", [settings])]
    for path in args.weights:
        if not path.exists():
            p.error(f"{path} is missing")
    return args


def main(argv=None):
    args = arguments(argv)
    identifier = Identifier(args.model, args.weights)
    how = "rough" if args.rough else "exact"
    found, boxes = identifier(args.photos, args.box, args.length, how)
    print(found.text(args.top))
    known = len(found.species)
    print(f"Only {known} northern mammals are known. Some others still get the closest name.")
    if args.length is not None and not found.used_length:
        print("Length was not used. This model works from the photograph alone.")
    if len(args.photos) == 1 and found.sides:
        print("A second photograph from another side makes the answer safer.")
    if args.box is None:
        places = " and ".join(",".join(map(str, b)) for b in boxes)
        print(f"Skull found at {places}. Use --box if that is wrong.")
    if args.save_crop:
        from PIL import Image

        with Image.open(args.photos[0]) as im:
            identifier.crop(im, boxes[0])[0].save(args.save_crop)


if __name__ == "__main__":
    sys.exit(main())
