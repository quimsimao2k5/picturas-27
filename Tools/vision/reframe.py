"""Cutting a picture to another format while keeping the people in it."""
FORMATS = {"9:16": (9, 16), "1:1": (1, 1), "4:5": (4, 5), "16:9": (16, 9)}
DEFAULTS = {"format": "9:16"}

SAME = 0.01      # difference between two proportions that nobody sees
HEADROOM = 0.1   # of the cut: faces are a bit above its centre
GROUP = 0.9      # of the cut that several faces may take to be shown together
COMPANION = 0.4  # of the main face: smaller ones are background


class InvalidReframe(ValueError):
    """Options of the reframe tool missing or not supported."""


def validate_params(params):
    params = {} if params is None else params
    if not isinstance(params, dict):
        raise InvalidReframe("Reframe parameters must be an object")
    options = {name: params.get(name, default) for name, default in DEFAULTS.items()}
    if options["format"] not in list(FORMATS):
        raise InvalidReframe(f"Reframe format must be one of {', '.join(FORMATS)}")
    return options


def crop_size(width, height, options):
    """Size of the largest cut with the chosen format, never enlarged; None if it has it already."""
    across, down = FORMATS[options["format"]]
    wanted = across / down
    if abs(width / height / wanted - 1) <= SAME:
        return None
    crop = (height * wanted, height) if width / height > wanted else (width, width / wanted)
    # even, because H.264 needs it and would add a black line
    return tuple(min(side, max(2, int(cut) // 2 * 2)) for side, cut in zip((width, height), crop))


def side(box):
    return max(box[2] - box[0], box[3] - box[1])


def aim(boxes, size, crop):
    """Centre of the cut that shows `boxes`, the most important one first.

    The others are only taken into account if they fit together with it.
    """
    area = main = boxes[0]
    for box in boxes[1:]:
        both = (*map(min, area[:2], box[:2]), *map(max, area[2:], box[2:]))
        fits = all(both[i + 2] - both[i] <= GROUP * crop[i] for i in (0, 1))
        if fits and side(box) >= COMPANION * side(main):
            area = both
    room = max(0, (crop[1] - (area[3] - area[1])) / 2)
    centre = (area[0] + area[2]) / 2, (area[1] + area[3]) / 2 + min(HEADROOM * crop[1], room)
    return tuple(min(max(c, cut / 2), whole - cut / 2) for c, cut, whole in zip(centre, crop, size))


def corners(centre, size, crop):
    """left, top, right, bottom of the cut, in whole pixels inside the picture."""
    left, top = (min(max(0, round(c - cut / 2)), whole - cut) for c, cut, whole in zip(centre, crop, size))
    return left, top, left + crop[0], top + crop[1]
