"""E008 silhouette challenger. The mask itself comes from skullid.crop."""

from PIL import Image

from skullid.crop import U2NETP, U2NETP_SHA, Masker

__all__ = ["U2NETP", "U2NETP_SHA", "Masker", "binary", "on_black", "silhouette"]


def binary(alpha):
    return alpha.convert("L").point(lambda x: 255 if x >= 128 else 0)


def silhouette(alpha):
    return binary(alpha).convert("RGB")


def on_black(im, mask):
    """Keep the photographed skull and replace everything outside its mask."""
    return Image.composite(im, Image.new("RGB", im.size), binary(mask))
