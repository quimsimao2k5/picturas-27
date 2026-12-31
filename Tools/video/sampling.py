"""Some frames of a video, to look at them before rendering it."""
import re
import subprocess
import tempfile

import numpy as np

from vision.track import PER_SECOND

CUT = 0.3  # how different two frames must be (0 to 1, ffmpeg's scene score) to be another shot


class Sampler:
    """Iterates over (frame number, pixels).

    `source` and `timeline` are the ffmpeg input and filters of the rendering, so the
    frame numbers are the same. With `find_cuts`, `cuts` has at the end the frames
    where another shot starts, looking at all of them and not only at the samples.
    """

    def __init__(self, source, timeline, fps, size, find_cuts=False):
        self.step = max(1, round(fps / PER_SECOND))
        self.cuts = []
        self._source, self._timeline, self._size, self._find_cuts = source, timeline, size, find_cuts

    def __iter__(self):
        width, height = self._size
        with tempfile.NamedTemporaryFile("r") as cuts, tempfile.TemporaryFile() as errors:
            graph = f"[0:v:0]{self._timeline},split[all][some];" if self._find_cuts else f"[0:v:0]{self._timeline}[some];"
            graph += f"[some]select='not(mod(n,{self.step}))',scale={width}:{height}[samples]"
            cmd = ["ffmpeg", "-nostdin", "-y", "-v", "error", *self._source]
            if self._find_cuts:
                # every frame goes through, since an output without any is an error
                graph += f";[all]scale=320:-2,setpts=N,select='gte(scene,0)',metadata=print:file={cuts.name}[cuts]"
            cmd += ["-filter_complex", graph, "-map", "[samples]", "-fps_mode", "passthrough",
                    "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
            if self._find_cuts:
                cmd += ["-map", "[cuts]", "-fps_mode", "passthrough", "-f", "null", "-"]
            decoder = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=errors)
            try:
                frame, length = 0, width * height * 3
                while len(raw := decoder.stdout.read(length)) == length:
                    yield frame, np.frombuffer(raw, np.uint8).reshape(height, width, 3)
                    frame += self.step
                decoder.stdout.close()
                if decoder.wait():
                    errors.seek(0)
                    raise RuntimeError(f"Could not analyse the video: {errors.read().decode(errors='replace')[-500:]}")
                scores = re.findall(r"^frame:\d+\s+pts:(\d+).*\nlavfi\.scene_score=([\d.]+)", cuts.read(), re.MULTILINE)
                self.cuts = [int(n) for n, score in scores if float(score) > CUT]
            finally:
                if decoder.poll() is None:
                    decoder.kill()
                    decoder.wait()
