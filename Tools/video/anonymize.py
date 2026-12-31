"""Finds what to hide in a video before rendering it (adapted from PL2-G5 and PL2-G6)."""
from sampling import Sampler
from vision import track
from vision.detect import detect, fit
from vision.hide import hide, kinds, validate_params

NOTHING = "No faces or licence plates were found, so nothing was hidden."
CHECK = "Faces or licence plates were hidden. Detection can miss some: watch the video before sharing it."


class Anonymizer:
    """Hides the areas chosen by the `anonymize` tools of a pipeline."""

    def __init__(self, tools):
        self._options = [validate_params(tool.get("params")) for tool in tools]
        self._frames = [{} for _ in tools]

    def analyse(self, source, timeline, info, expected_frames, progress):
        """Looks at some frames (see Sampler)."""
        size = info["width"], info["height"]
        wanted = {kind for options in self._options for kind in kinds(options)}
        samples = []
        for frame, pixels in Sampler(source, timeline, info["fps"], fit(*size)):
            samples.append((frame, detect(pixels, wanted, track.MIN_SCORE, size)))
            progress(min(1.0, frame / expected_frames))
        tracks = track.follow(samples, info["fps"])
        self._frames = [track.boxes_per_frame([t for t in tracks if t[0] in kinds(options)], info["fps"])
                        for options in self._options]

    def apply(self, frame, pixels):
        for options, frames in zip(self._options, self._frames):
            hide(pixels, frames.get(frame, []), options)

    def outcome(self):
        """(message for the user, operations that changed nothing)"""
        unused = sum(not frames for frames in self._frames)
        return (NOTHING if unused == len(self._frames) else CHECK), unused
