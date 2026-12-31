"""Cuts a video to another format with a virtual camera that follows the people in it.

Group PL3-G1 cut around the centre and left following the subject for later
(UC-VID-005, Q1). The whole path of the camera is known before rendering, so it
moves smoothly without falling behind.
"""
import numpy as np
from PIL import Image

from effects import apply_frame_effects
from sampling import Sampler
from vision import track
from vision.detect import FACES, detect, fit
from vision.reframe import aim, corners, crop_size, side, validate_params

NOTHING = "No face was found to follow, so the video was cut around its centre."
SAME = "The video already has the chosen format, so it was not reframed."

STILL = 0.08   # of the cut: the camera does not react to smaller movements
SMOOTH = 0.4   # s, standard deviation of the smoothing of its movement

# Effects that change where things are; the others do not matter to find a face
GEOMETRY = {"rotate", "resize", "cut", "border"}


def camera(targets, crop, fps):
    """Smooth path from the wanted centre in each frame of one shot."""
    path = np.array(targets, float)
    still = np.array(crop) * STILL
    for i in range(1, len(path)):
        path[i] = np.clip(path[i - 1], path[i] - still, path[i] + still)
    reach = max(1, round(3 * SMOOTH * fps))
    weights = np.exp(-0.5 * (np.arange(-reach, reach + 1) / (SMOOTH * fps)) ** 2)
    padded = np.pad(path, ((reach, reach), (0, 0)), mode="edge")
    return np.stack([np.convolve(axis, weights / weights.sum(), "valid") for axis in padded.T], axis=1)


def shot_targets(samples, start, end, size, crop, fps):
    """Wanted centre in each frame of a shot, or None if nobody is in it."""
    people = []  # (importance, box in each frame): a big face for a long time is the subject
    for found in track.follow(samples, fps):
        frames = {n: boxes[0] for n, boxes in track.boxes_per_frame([found], fps).items() if start <= n < end}
        people.append((sum(map(side, frames.values())), frames))
    people.sort(key=lambda person: -person[0])
    targets = []
    for n in range(start, end):
        boxes = [frames[n] for _, frames in people if n in frames]
        targets.append(aim(boxes, size, crop) if boxes else None)
    known = next((target for target in targets if target), None)
    if known is None:
        return None
    # with nobody in sight the camera waits where it was
    for i, target in enumerate(targets):
        known = targets[i] = target or known
    return targets


class Reframer:
    """Applies the `reframe` tool, which comes after the effects in `before`."""

    def __init__(self, tool, before):
        self._options = validate_params(tool.get("params"))
        self._before = [t for t in before if t["procedure"] in GEOMETRY]
        self._size = self._crop = self._path = None
        self._found = False

    def analyse(self, source, timeline, info, expected_frames, progress):
        """Decides where the camera is in each frame."""
        original = info["width"], info["height"]
        # the values of those effects are in pixels of the original size
        sampler = Sampler(source, timeline, info["fps"], original if self._before else fit(*original), find_cuts=True)
        samples = []
        for frame, pixels in sampler:
            if self._before:
                pixels = np.asarray(apply_frame_effects(Image.fromarray(pixels), self._before))
            if self._size is None:
                self._size = (pixels.shape[1], pixels.shape[0]) if self._before else original
                self._crop = crop_size(*self._size, self._options)
                if self._crop is None:
                    return
            samples.append((frame, detect(pixels, [FACES], track.MIN_SCORE, self._size)))
            progress(min(1.0, frame / expected_frames))
        if not samples:
            return
        end = samples[-1][0] + sampler.step
        starts = [0, *(cut for cut in sampler.cuts if 0 < cut < end)]
        centre = self._size[0] / 2, self._size[1] / 2
        shots = []
        for start, stop in zip(starts, [*starts[1:], end]):
            targets = shot_targets([s for s in samples if start <= s[0] < stop], start, stop,
                                   self._size, self._crop, info["fps"])
            self._found = self._found or targets is not None
            shots.append(camera(targets or [centre] * (stop - start), self._crop, info["fps"]))
        self._path = np.concatenate(shots)

    def apply(self, frame, image):
        if self._path is None:
            return image
        return image.crop(corners(self._path[min(frame, len(self._path) - 1)], self._size, self._crop))

    def outcome(self):
        """(message for the user or None, operations that changed nothing)"""
        if self._path is None:
            return SAME, 1
        return (None if self._found else NOTHING), 0
