"""Anonymization: rules, tracks, and real detections in pictures and videos.

data/plate.jpg: "2016-10-24 Lissabon 6258", CC0; data/face.jpg: "1er comte de paraty",
public domain; both from Wikimedia Commons.
"""
import subprocess
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from video_processor import probe, process_video
from vision import track
from vision.detect import FACES, PLATES, Detection, detect
from vision.hide import DEFAULTS, InvalidAnonymization, hide, validate_params

DATA = Path(__file__).parent / "data"
PLATE, FACE = DATA / "plate.jpg", DATA / "face.jpg"


def picture(path):
    return np.asarray(Image.open(path).convert("RGB")).copy()


def anonymize(**params):
    return {"procedure": "anonymize", "params": params}


def detail(pixels):
    """How much fine detail there is: near zero in a hidden area."""
    grey = pixels.astype(float).mean(axis=2)
    return np.abs(np.diff(grey, axis=1)).mean()


@pytest.mark.parametrize("params", [
    [], {"faces": 1}, {"faces": False, "plates": False}, {"style": "sticker"}, {"strength": 5}, {"strength": []},
])
def test_invalid_options(params):
    with pytest.raises(InvalidAnonymization):
        validate_params(params)


def test_missing_options_hide_everything():
    assert validate_params(None) == validate_params({}) == DEFAULTS


@pytest.mark.parametrize("path, kind", [(PLATE, PLATES), (FACE, FACES)])
def test_real_detections(path, kind):
    found = detect(picture(path), [FACES, PLATES])
    assert [d.kind for d in found] == [kind]
    assert detect(picture(path), [PLATES if kind == FACES else FACES]) == []


@pytest.mark.parametrize("style", ["blur", "pixelate"])
@pytest.mark.parametrize("strength", ["low", "medium", "high"])
@pytest.mark.parametrize("path", [PLATE, FACE])
def test_hidden_areas_are_no_longer_recognised(path, style, strength):
    before, after = picture(path), picture(path)
    [found] = detect(before, [FACES, PLATES])
    hide(after, [found.box], {**DEFAULTS, "style": style, "strength": strength})
    assert detect(after, [FACES, PLATES]) == []
    x0, y0, x1, y1 = map(int, found.box)
    assert detail(after[y0:y1, x0:x1]) < detail(before[y0:y1, x0:x1]) / 2
    after[max(0, y0 - 60):y1 + 60, max(0, x0 - 60):x1 + 60] = before[max(0, y0 - 60):y1 + 60, max(0, x0 - 60):x1 + 60]
    assert (after == before).all()  # nothing else changed


def test_hiding_at_the_edges_and_tiny_or_empty_areas():
    pixels = picture(FACE)
    hide(pixels, [(-50, -50, 5, 5), (10, 10, 10, 10), (9999, 0, 10010, 9), (3, 3, 4, 4)], DEFAULTS)


def face(x, score=0.9, size=10):
    return Detection(FACES, (x, 0, x + size, size), score)


def test_a_moving_face_is_one_track_even_with_gaps():
    samples = [(f, [face(f)] if f not in (9, 12) else []) for f in range(0, 30, 3)]
    [(kind, boxes)] = track.follow(samples, 30)
    assert kind == FACES and [f for f, _ in boxes] == [0, 3, 6, 15, 18, 21, 24, 27]
    frames = track.boxes_per_frame([(kind, boxes)], 30)
    assert frames[10] == [pytest.approx((10, 0, 20, 10))]  # interpolated
    assert sorted(frames) == list(range(0, 27 + 15 + 1))   # and held at the end


def test_tracks_start_before_the_first_detection():
    [found] = track.follow([(60, [face(5)])], 30)
    assert min(track.boxes_per_frame([found], 30)) == 45


def test_two_faces_crossing_do_not_leave_a_gap():
    samples = [(f, [face(f * 2), face(120 - f * 2)]) for f in range(0, 61, 3)]
    frames = track.boxes_per_frame(track.follow(samples, 30), 30)
    assert all(len(frames[f]) == 2 for f in range(61))


def test_a_single_weak_detection_is_noise_but_several_are_not():
    assert track.follow([(0, [face(0, 0.55)]), (3, [])], 30) == []
    assert len(track.follow([(f, [face(0, 0.55)]) for f in (0, 3, 6)], 30)) == 1
    far = track.follow([(0, [face(0)]), (3, [face(300)])], 30)
    assert len(far) == 2


# --- video ---

def plate_video(path, filters, seconds, fps=25, size=(640, 486)):
    """The car photo moving in a black background, with sound."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                    f"color=black:size={size[0]}x{size[1]}:rate={fps}:duration={seconds}",
                    "-loop", "1", "-framerate", str(fps), "-t", str(seconds), "-i", str(PLATE),
                    "-f", "lavfi", "-i", f"sine=duration={seconds}",
                    "-filter_complex", f"[0][1]overlay={filters}[v]", "-map", "[v]", "-map", "2:a",
                    "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", str(path)], check=True)
    return str(path)


def frames_of(path):
    info = probe(path)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, info["height"], info["width"], 3)


def plate_box():
    [found] = detect(picture(PLATE), [PLATES])
    return found.box


def test_every_frame_is_hidden_while_it_moves_and_from_the_first_moment(tmp_path):
    # nothing for 0.94 s (between two analysed frames), then the car moves right 80 px/s
    source = plate_video(tmp_path / "in.mp4", "x='-200+80*t':y=0:enable='gte(t,0.94)'", 3)
    out, progress = str(tmp_path / "out.mp4"), []
    result = process_video(source, out, [anonymize(style="pixelate")], progress.append)
    before, after = frames_of(source), frames_of(out)
    assert len(after) == len(before) == 75 and result["has_audio"]
    x0, y0, x1, y1 = plate_box()
    shown = [n for n in range(75) if before[n].max() > 100]
    assert shown[0] == 24
    for n in shown:
        left = -200 + 80 * n / 25
        area = np.s_[int(y0):int(y1), int(x0 + left):int(x1 + left)]
        assert detail(after[n][area]) < detail(before[n][area]) / 2, n
    assert "watch the video" in result["notice"] and result["unused_ops"] == 0
    assert progress == sorted(progress) and progress[-1] == 100


@pytest.mark.parametrize("before, after", [([], []), (["binarization"], []), ([], ["rotate", "cut"])])
def test_other_effects_and_time_changes_keep_it_hidden(tmp_path, before, after):
    known = {"binarization": {"threshold": 250}, "rotate": {"degrees": 0},
             "cut": {"left": 0, "top": 0, "right": 640, "bottom": 486}}
    tools = lambda names: [{"procedure": name, "params": known[name]} for name in names]  # noqa: E731
    source = plate_video(tmp_path / "in.mp4", "x='40*t':y=0", 4)
    time_tools = [{"procedure": "trim", "params": {"start": 1, "end": 3}}, {"procedure": "speed", "params": {"factor": 2}}]
    result = process_video(source, str(tmp_path / "out.mp4"),
                           [*tools(before), *time_tools, anonymize(faces=False), *tools(after)])
    assert result["duration"] == pytest.approx(1, abs=0.1)
    for pixels in frames_of(str(tmp_path / "out.mp4")):
        assert detect(pixels, [PLATES]) == []


def test_nothing_found_is_said_and_not_charged(sample_video, tmp_path):
    out = str(tmp_path / "out.mp4")
    result = process_video(sample_video, out, [anonymize()])
    assert "nothing was hidden" in result["notice"] and result["unused_ops"] == 1
    both = process_video(sample_video, out, [anonymize(), {"procedure": "remove_silences"}])
    assert "nothing was hidden" in both["notice"] and "No pauses" in both["notice"] and both["unused_ops"] == 2
    frames = process_video(sample_video, str(tmp_path / "f"),
                           [anonymize(), {"procedure": "extract_frames", "params": {"count": 2}}])
    assert frames["unused_ops"] == 1


def test_portrait_phone_video_keeps_its_shape(tmp_path):
    flat, phone = tmp_path / "flat.mp4", str(tmp_path / "phone.mp4")
    source = plate_video(flat, "x=0:y=0", 1, fps=10)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-display_rotation", "90", "-i", source, "-c", "copy", phone], check=True)
    result = process_video(phone, str(tmp_path / "out.mp4"), [{"procedure": "brightness", "params": {"brightness": 1}}])
    assert (result["width"], result["height"]) == (486, 640)
    expected, got = frames_of(phone)[5].astype(int), frames_of(str(tmp_path / "out.mp4"))[5].astype(int)
    assert np.abs(expected - got).mean() < 5
