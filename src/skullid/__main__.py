"""python -m skullid PHOTO names one skull seen from below."""

import argparse
import sys
from pathlib import Path

from skullid.identify import MODEL, WEIGHTS, Identifier


def arguments(argv=None):
    p = argparse.ArgumentParser(prog="python -m skullid", description=__doc__)
    p.add_argument("photo", type=Path)
    p.add_argument(
        "--box", help="skull as left,top,right,bottom in pixels, found automatically"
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
    p.add_argument("--weights", type=Path, default=WEIGHTS)
    args = p.parse_args(argv)
    if args.box:
        try:
            args.box = [int(v) for v in args.box.split(",")]
        except ValueError:
            args.box = []
        if len(args.box) != 4:
            p.error("--box needs four whole numbers, such as 120,80,900,640")
    for path in (args.photo, args.model, args.weights):
        if not path.exists():
            p.error(f"{path} is missing")
    return args


def main(argv=None):
    args = arguments(argv)
    identifier = Identifier(args.model, args.weights)
    how = "rough" if args.rough else "exact"
    found, box = identifier(args.photo, args.box, args.length, how)
    print(found.text(args.top))
    print("Only 30 northern mammals are known. Others usually get the closest name.")
    if args.length is not None and not found.used_length:
        print("Length was not used. This model works from the photograph alone.")
    if args.box is None:
        print("Skull found at " + ",".join(map(str, box)) + ". Use --box if that is wrong.")
    if args.save_crop:
        from PIL import Image

        with Image.open(args.photo) as im:
            identifier.crop(im, box)[0].save(args.save_crop)


if __name__ == "__main__":
    sys.exit(main())
