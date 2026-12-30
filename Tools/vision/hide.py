"""Hiding parts of a picture, so that they cannot be recovered."""
import cv2

STYLES = ("blur", "pixelate")
# Cells that remain along the longest side of a hidden area
CELLS = {"low": 10, "medium": 7, "high": 4}
PADDING = 0.2  # of the longest side, on each side

DEFAULTS = {"faces": True, "plates": True, "style": "blur", "strength": "medium"}


class InvalidAnonymization(ValueError):
    """Options of the anonymization tool missing or not supported."""


def validate_params(params):
    params = {} if params is None else params
    if not isinstance(params, dict):
        raise InvalidAnonymization("Anonymization parameters must be an object")
    options = {name: params.get(name, default) for name, default in DEFAULTS.items()}
    if not isinstance(options["faces"], bool) or not isinstance(options["plates"], bool):
        raise InvalidAnonymization("Anonymization faces and plates must be true or false")
    if not options["faces"] and not options["plates"]:
        raise InvalidAnonymization("Choose faces, licence plates or both")
    if options["style"] not in STYLES:
        raise InvalidAnonymization("Anonymization style must be blur or pixelate")
    if options["strength"] not in list(CELLS):
        raise InvalidAnonymization("Anonymization strength must be low, medium or high")
    return options


def kinds(options):
    return [kind for kind in ("faces", "plates") if options[kind]]


def hide(pixels, boxes, options):
    """Hides `boxes` in the array itself.

    Both styles keep only a few cells of each area, so sharpening the blur does not
    bring the face back.
    """
    height, width = pixels.shape[:2]
    for x0, y0, x1, y1 in boxes:
        pad = max(x1 - x0, y1 - y0) * PADDING
        left, top = max(0, int(x0 - pad)), max(0, int(y0 - pad))
        right, bottom = min(width, round(x1 + pad)), min(height, round(y1 + pad))
        w, h = right - left, bottom - top
        if w <= 0 or h <= 0:
            continue
        cell = max(w, h) / CELLS[options["strength"]]
        area = pixels[top:bottom, left:right]
        small = cv2.resize(area, (max(1, round(w / cell)), max(1, round(h / cell))), interpolation=cv2.INTER_AREA)
        smooth = cv2.INTER_NEAREST if options["style"] == "pixelate" else cv2.INTER_CUBIC
        pixels[top:bottom, left:right] = cv2.resize(small, (w, h), interpolation=smooth).reshape(area.shape)
