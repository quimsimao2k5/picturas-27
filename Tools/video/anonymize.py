"""Finds what to hide in a video before rendering it (adapted from PL2-G5 and PL2-G6)."""
import subprocess
import tempfile

import numpy as np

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
        """Looks at some frames. `source` and `timeline` are the ffmpeg input and filters of
        the rendering, so the frame numbers are the same."""
        step = max(1, round(info["fps"] / track.PER_SECOND))
        size = info["width"], info["height"]
        width, height = fit(*size)
        wanted = {kind for options in self._options for kind in kinds(options)}
        cmd = ["ffmpeg", "-nostdin", "-v", "error", *source, "-map", "0:v:0", "-an",
               "-vf", f"{timeline},select='not(mod(n,{step}))',scale={width}:{height}",
               "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        samples = []
        with tempfile.TemporaryFile() as errors:
            decoder = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=errors)
            try:
                while len(raw := decoder.stdout.read(width * height * 3)) == width * height * 3:
                    picture = np.frombuffer(raw, np.uint8).reshape(height, width, 3)
                    frame = len(samples) * step
                    samples.append((frame, detect(picture, wanted, track.MIN_SCORE, size)))
                    progress(min(1.0, frame / expected_frames))
                decoder.stdout.close()
                if decoder.wait():
                    errors.seek(0)
                    raise RuntimeError(f"Could not analyse the video: {errors.read().decode(errors='replace')[-500:]}")
            finally:
                if decoder.poll() is None:
                    decoder.kill()
                    decoder.wait()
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
