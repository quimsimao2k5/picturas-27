"""Silence removal, adapted from PL2-G6 (Phase 1, UC-VID-001).

Finds the pauses in the audio and cuts them from sound and picture at the same
instants. Cuts are aligned to the frame grid, so every kept piece has the same
length in both streams and they cannot drift apart.

No audio, no pauses or almost only silence is a successful no-op, with the reason.
"""
import math
import subprocess
import tempfile
import threading
from fractions import Fraction
from pathlib import Path

# name: (minimum, maximum, default). Defaults are the "balanced" profile.
LIMITS = {
    "threshold": (-60.0, -20.0, -35.0),  # dBFS: quieter than this is silence
    "minPause": (0.3, 5.0, 0.7),         # s: shorter pauses are kept
    "margin": (0.0, 1000.0, 150.0),      # ms kept before and after speech
}
MERGE_GAP = 0.1            # s: pauses closer than this become one
MAX_SILENCE_RATIO = 0.95   # above this the options do not suit the video
FADE = 0.01                # s: avoids clicks where two pieces meet
WINDOW = 0.01              # s: analysis resolution
SAMPLE_RATE = 16000
VOICE_BAND = "highpass=f=200,lowpass=f=3400"
# Audio that starts late or has gaps is padded, so sample n is always time n / rate
ALIGN_AUDIO = "aresample=async=1:first_pts=0"


class InvalidSilence(ValueError):
    """Silence removal options missing, not numeric or out of range."""


def validate_params(params):
    params = {} if params is None else params
    if not isinstance(params, dict):
        raise InvalidSilence("Silence removal parameters must be an object")
    options = {}
    for name, (low, high, default) in LIMITS.items():
        value = params.get(name, default)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
            raise InvalidSilence(f"Silence removal {name} must be a number between {low:g} and {high:g}")
        options[name] = float(value)
    options["music"] = params.get("music", False)
    if not isinstance(options["music"], bool):
        raise InvalidSilence("Silence removal music must be true or false")
    return options


def describe(result):
    """What happened, for the user."""
    if result["reason"] == "no_audio":
        return "This video has no sound, so there are no silences to remove."
    if result["reason"] == "no_pauses":
        return "No pauses were found, so nothing was cut. Try the Aggressive profile."
    if result["reason"] == "mostly_silent":
        return "Almost all of the sound counts as silence, so nothing was cut. Try the Gentle profile."
    plural = "" if result["cuts"] == 1 else "s"
    return f"Found {result['cuts']} pause{plural}: the video gets {result['removed']:.1f} s shorter."


def _merge(pauses):
    merged = []
    for start, end in pauses:
        if merged and start - merged[-1][1] < MERGE_GAP:
            merged[-1] = (merged[-1][0], end)
        else:
            merged.append((start, end))
    return merged


def find_pauses(levels, duration, options):
    """(pauses, reason): [start, end] in seconds, or why there is nothing to cut."""
    runs, start = [], None
    for index, level in enumerate([*levels, math.inf]):
        if level < options["threshold"]:
            start = index if start is None else start
        elif start is not None:
            runs.append((start * WINDOW, min(index * WINDOW, duration)))
            start = None
    if sum(end - begin for begin, end in runs) > MAX_SILENCE_RATIO * duration:
        return [], "mostly_silent"

    margin = options["margin"] / 1000
    pauses = [(begin + margin, end - margin) for begin, end in _merge(runs)]
    # The minimum counts after the margins; tolerance for floating point only.
    pauses = _merge([p for p in pauses if p[1] - p[0] >= options["minPause"] - 1e-9])
    return pauses, None if pauses else "no_pauses"


def kept_frames(pauses, total_frames, fps, limit=None):
    """Frame ranges [first, end) that stay, optionally only the first `limit` seconds."""
    kept, cursor = [], 0
    for start, end in pauses:
        first, last = round(start * fps), min(round(end * fps), total_frames)
        if first > cursor:
            kept.append((cursor, first))
        cursor = max(cursor, last)
    if cursor < total_frames:
        kept.append((cursor, total_frames))
    if limit is None:
        return kept

    budget, shown = max(1, round(limit * fps)), []
    for first, end in kept:
        if budget <= 0:
            break
        shown.append((first, min(end, first + budget)))
        budget -= end - first
    return shown


def _run(cmd, timeout, on_stdout):
    """Runs ffmpeg feeding its stdout to `on_stdout`; killed after `timeout` seconds."""
    with tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=errors)
        timer = threading.Timer(timeout, process.kill)
        timer.start()
        try:
            on_stdout(process.stdout)
            code = process.wait()
        finally:
            timer.cancel()
            if process.poll() is None:
                process.kill()
                process.wait()
            process.stdout.close()
        if code:
            errors.seek(0)
            detail = errors.read().decode(errors="replace").strip()[-500:]
            raise RuntimeError(f"Could not remove silences: {detail or 'time limit exceeded'}")


def read_levels(path, duration, music, progress, timeout):
    """Loudness (dBFS) of each 10 ms of audio, streamed so memory use stays flat."""
    import numpy as np

    window = round(SAMPLE_RATE * WINDOW)
    filters = ALIGN_AUDIO + (f",{VOICE_BAND}" if music else "")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:a:0",
           "-af", filters, "-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "s16le", "-"]
    levels = []

    def consume(stdout):
        # 5 s per read; a buffered pipe only returns less at the end of the audio
        while data := stdout.read(window * 2 * 500):
            samples = np.frombuffer(data[:len(data) // 2 * 2], dtype=np.int16)
            samples = samples[:len(samples) // window * window].reshape(-1, window) / 32768
            rms = np.sqrt(np.mean(samples ** 2, axis=1))
            levels.extend((20 * np.log10(rms + 1e-10)).tolist())
            progress(min(1.0, len(levels) * WINDOW / duration))

    _run(cmd, timeout, consume)
    return levels


def cut_graph(kept, fps_str):
    """ffmpeg graph that keeps the given frame ranges of picture and sound.

    One trim per piece instead of a single `select` expression, which ffmpeg 7
    rejects above 100 terms.
    """
    fps, count = Fraction(fps_str), len(kept)

    def outputs(name):
        return "".join(f"[{name}{i}]" for i in range(count))

    # A constant frame rate makes frame n start at exactly n / fps; H.264 needs even sizes.
    graph = [f"[0:v:0]fps={fps_str}:start_time=0,pad=ceil(iw/2)*2:ceil(ih/2)*2,split={count}{outputs('p')}",
             f"[0:a:0]{ALIGN_AUDIO},asplit={count}{outputs('s')}"]
    for i, (first, end) in enumerate(kept):
        start, stop = float(first / fps), float(end / fps)
        fade = min(FADE, (stop - start) / 4)
        sound = [f"atrim=start={start:.6f}:end={stop:.6f}", "asetpts=PTS-STARTPTS"]
        if i > 0:
            sound.append(f"afade=t=in:d={fade:.4f}")
        if i < count - 1:
            sound.append(f"afade=t=out:st={stop - start - fade:.6f}:d={fade:.4f}")
        graph.append(f"[p{i}]trim=start_frame={first}:end_frame={end},setpts=PTS-STARTPTS[v{i}]")
        graph.append(f"[s{i}]{','.join(sound)}[a{i}]")
    graph.append("".join(f"[v{i}][a{i}]" for i in range(count)) + f"concat=n={count}:v=1:a=1[v][a]")
    return ";\n".join(graph)


def remove_silences(input_path, output_path, info, params, progress, limit=None):
    """Writes the video without its pauses to `output_path` (MP4/H.264 + AAC).

    `info` comes from `probe`. `limit` keeps only the first seconds of the result
    (preview). Returns {"cuts", "removed" (s), "reason"}; when there is nothing to
    cut, `reason` says why and no file is written.
    """
    options = validate_params(params)
    duration, fps = info["duration"], float(Fraction(info["fps_str"]))
    timeout = 60 + 3 * duration
    pauses, reason = [], "no_audio"
    if info["has_audio"]:
        levels = read_levels(input_path, duration, options["music"],
                             lambda done: progress(int(done * 20)), timeout)
        pauses, reason = find_pauses(levels, duration, options)

    if not pauses:
        return {"cuts": 0, "removed": 0.0, "reason": reason}

    kept = kept_frames(pauses, max(1, round(duration * fps)), fps, limit)
    expected = sum(end - first for first, end in kept) / fps
    with tempfile.TemporaryDirectory(prefix="silence-", dir=Path(output_path).parent) as work:
        # In a file because hundreds of cuts do not fit in the command line.
        script, partial = Path(work) / "graph.txt", Path(work) / "cut.mp4"
        script.write_text(cut_graph(kept, info["fps_str"]))
        cmd = ["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(input_path),
               "-/filter_complex", str(script), "-map", "[v]", "-map", "[a]",
               "-r", info["fps_str"], "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
               "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
               "-t", f"{expected:.6f}", "-progress", "pipe:1", "-nostats", str(partial)]

        def consume(stdout):
            for line in stdout:
                name, _, value = line.decode(errors="replace").strip().partition("=")
                if name == "out_time_us" and value.lstrip("-").isdigit():
                    done = max(0, int(value)) / 1e6 / expected
                    progress(min(99, 20 + int(done * 79)))

        _run(cmd, timeout, consume)
        Path(partial).replace(output_path)
    progress(100)
    return {"cuts": len(pauses), "removed": sum(end - start for start, end in pauses), "reason": None}
