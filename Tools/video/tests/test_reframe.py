"""Reframing: the size and place of the cut, the path of the camera, and real videos.

data/face.jpg: see test_anonymize.py.
"""
import subprocess
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from reframe import NOTHING, SAME, STILL, camera, shot_targets
from sampling import Sampler
from video_processor import probe, process_video
from vision.detect import FACES, Detection, detect
from vision.reframe import DEFAULTS, FORMATS, InvalidReframe, aim, corners, crop_size, validate_params

FACE = Path(__file__).parent / "data" / "face.jpg"


def reframe(name="9:16"):
    return {"procedure": "reframe", "params": {"format": name}}


# --- size and place of the cut ---

@pytest.mark.parametrize("params", [[], "9:16", {"format": "4:3"}, {"format": None}, {"format": ["1:1"]}])
def test_invalid_options(params):
    with pytest.raises(InvalidReframe):
        validate_params(params)


def test_missing_options():
    assert validate_params(None) == validate_params({}) == DEFAULTS


@pytest.mark.parametrize("name", list(FORMATS))
@pytest.mark.parametrize("size", [(1920, 1080), (1080, 1920), (640, 487), (333, 1001), (3840, 2160)])
def test_largest_cut_in_the_format(size, name):
    crop = crop_size(*size, {"format": name})
    across, down = FORMATS[name]
    if crop is None:
        assert size[0] / size[1] == pytest.approx(across / down, rel=0.01)
        return
    assert crop[0] <= size[0] and crop[1] <= size[1]
    assert not crop[0] % 2 and not crop[1] % 2
    assert crop[0] / crop[1] == pytest.approx(across / down, abs=4 / min(crop))
    assert size[0] - crop[0] <= 1 or size[1] - crop[1] <= 1


@pytest.mark.parametrize("size", [(854, 480), (1920, 1088)])
def test_almost_the_same_format_is_not_cut(size):
    assert crop_size(*size, {"format": "16:9"}) is None


def test_tiny_pictures_do_not_break():
    for size in [(1, 1), (1, 50), (50, 1), (3, 2)]:
        for name in FORMATS:
            crop = crop_size(*size, {"format": name})
            if crop:
                box = corners((size[0] / 2, size[1] / 2), size, crop)
                assert box[0] >= 0 and box[2] <= size[0] and box[2] > box[0] and box[3] > box[1]


def test_faces_are_shown_together_only_if_they_fit():
    size, crop = (1920, 1080), (606, 1080)
    main, near, far, crowd = (900, 400, 1000, 500), (1200, 400, 1300, 500), (100, 400, 200, 500), (600, 400, 620, 420)
    assert aim([main], size, crop)[0] == 950
    assert aim([main, near], size, crop)[0] == 1100
    assert aim([main, far], size, crop)[0] == 950   # does not fit: the main one
    assert aim([main, crowd], size, crop)[0] == 950  # too small: background
    assert aim([far], size, crop)[0] == 303         # never outside the picture


def test_faces_are_above_the_centre_of_a_shorter_cut():
    x, y = aim([(500, 900, 600, 1000)], (1080, 1920), (1080, 606))
    assert (x, y) == (540, pytest.approx(950 + 60.6))
    top = y - 303
    assert top < 900 and 1000 < top + 606


# --- path of the camera ---

CROP, SIZE = (606, 1080), (1920, 1080)


def test_the_camera_ignores_small_movements():
    shaking = [(960 + 0.9 * STILL * CROP[0] * (-1) ** (n // 7), 540) for n in range(150)]
    path = camera(shaking, CROP, 25)[:, 0]
    assert np.ptp(path) <= 2 * STILL * CROP[0]
    assert np.abs(np.diff(path[40:])).max() < 0.01


def test_the_camera_follows_smoothly_without_falling_behind():
    walking = [(400 + 8 * n, 540) for n in range(150)]  # 200 px/s
    path = camera(walking, CROP, 25)[:, 0]
    assert np.abs(path - [x for x, _ in walking]).max() <= CROP[0] * (STILL + 0.1)
    jump = [(400 if n < 75 else 1400, 540) for n in range(150)]
    steps = np.diff(camera(jump, CROP, 25)[:, 0])
    assert steps.min() >= 0 and steps.max() < 50  # a movement, not a jump
    assert np.abs(np.diff(steps)).max() < 5       # which starts and ends slowly


def face(x, side=100, score=0.9):
    return Detection(FACES, (x, 400, x + side, 400 + side), score)


def test_the_subject_is_the_biggest_face_for_longer():
    samples = [(n, [face(1500, 60), face(200, 120)]) for n in range(0, 100, 3)]
    assert {x for x, _ in shot_targets(samples, 0, 100, SIZE, CROP, 25)} == {303}


def test_the_camera_waits_when_the_subject_leaves():
    samples = [(n, [face(1000)] if 30 <= n < 60 else []) for n in range(0, 150, 3)]
    targets = shot_targets(samples, 0, 150, SIZE, CROP, 25)
    assert len(targets) == 150 and {x for x, _ in targets} == {1050}
    assert shot_targets([(0, []), (3, [])], 0, 6, SIZE, CROP, 25) is None


# --- video ---

def face_video(path, x, seconds, size=(640, 360), fps=25, background="gray", y="100"):
    """A face at the x given by an ffmpeg expression, with sound."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                    f"color={background}:size={size[0]}x{size[1]}:rate={fps}:duration={seconds}",
                    "-loop", "1", "-framerate", str(fps), "-t", str(seconds), "-i", str(FACE),
                    "-f", "lavfi", "-i", f"sine=duration={seconds}",
                    "-filter_complex", f"[1]scale=-2:160[f];[0][f]overlay=x='{x}':y='{y}'[v]", "-map", "[v]", "-map", "2:a",
                    "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", str(path)], check=True)
    return str(path)


def frames_of(path):
    info = probe(path)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, info["height"], info["width"], 3)


def detail(pixels):
    """How much fine detail there is: near zero in a hidden area."""
    return np.abs(np.diff(pixels.astype(float).mean(axis=2), axis=1)).mean()


def face_places(path, every=5):
    """Horizontal centre of the face in some frames, from 0 to 1."""
    pictures = frames_of(path)
    places = []
    for pixels in pictures[::every]:
        found = detect(pixels, [FACES])
        assert len(found) == 1, f"{len(found)} faces"
        places.append((found[0].box[0] + found[0].box[2]) / 2 / pixels.shape[1])
    return places


def test_follows_a_moving_face(tmp_path):
    source = face_video(tmp_path / "in.mp4", "20+110*t", 4)
    out, progress = str(tmp_path / "out.mp4"), []
    result = process_video(source, out, [reframe()], progress.append)
    assert (result["width"], result["height"]) == (202, 360)
    assert result["frames"] == 100 and result["has_audio"]
    assert "notice" not in result and result["unused_ops"] == 0
    places = face_places(out)
    assert max(places) < 0.75 and min(places) > 0.25
    assert progress == sorted(progress) and progress[-1] == 100


def test_another_shot_is_a_cut_and_not_a_movement(tmp_path):
    left = face_video(tmp_path / "a.mp4", "20", 1.08)  # the cut is not in an analysed frame
    right = face_video(tmp_path / "b.mp4", "480", 1, background="white")
    source, out = str(tmp_path / "in.mp4"), str(tmp_path / "out.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", left, "-i", right, "-filter_complex",
                    "[0:v][1:v]concat[v]", "-map", "[v]", "-crf", "16", source], check=True)
    sampler = Sampler(["-i", source], "fps=25", 25, (64, 36), find_cuts=True)
    assert len(list(sampler)) == 26 and sampler.cuts == [27]
    process_video(source, out, [reframe()])
    places = face_places(out, every=1)
    assert np.ptp(places[:27]) < 0.03 and np.ptp(places[27:]) < 0.03
    assert max(places) < 0.75 and min(places) > 0.25


def test_no_faces_cuts_the_centre_and_says_so(sample_video, tmp_path):
    out = str(tmp_path / "out.mp4")
    result = process_video(sample_video, out, [reframe("1:1")])
    assert (result["width"], result["height"]) == (240, 240)
    assert result["notice"] == NOTHING and result["unused_ops"] == 0
    expected = frames_of(sample_video)[:, :, 40:280].astype(int)
    assert np.abs(expected - frames_of(out)).mean() < 5


def test_a_video_in_the_format_is_left_as_it_was(tmp_path):
    source = face_video(tmp_path / "in.mp4", "20", 1)
    result = process_video(source, str(tmp_path / "out.mp4"), [reframe("16:9")])
    assert (result["width"], result["height"]) == (640, 360)
    assert result["notice"] == SAME and result["unused_ops"] == 1


def test_effects_before_and_after_keep_their_place(tmp_path):
    source, out = face_video(tmp_path / "in.mp4", "480", 1), str(tmp_path / "out.mp4")
    border = {"procedure": "border", "params": {"borderWidth": 20, "r": 255, "g": 0, "b": 0}}
    after = process_video(source, out, [reframe("1:1"), border])
    assert (after["width"], after["height"]) == (400, 400)
    assert frames_of(out)[3][:15, :, 0].min() > 200
    # half the size and turned: the subject is looked for in the picture as it is there
    cut = {"procedure": "cut", "params": {"left": 320, "top": 0, "right": 640, "bottom": 360}}
    turned = [{"procedure": "resize", "params": {"width": 1280, "height": 720}}, {**cut, "params": {
        "left": 640, "top": 0, "right": 1280, "bottom": 720}}, {"procedure": "binarization", "params": {"threshold": 0}}]
    result = process_video(source, out, [*turned[:2], reframe()])
    assert (result["width"], result["height"]) == (404, 720)
    assert all(0.25 < place < 0.75 for place in face_places(out))
    process_video(source, out, [turned[2], reframe()])  # all white, but the face was there
    assert process_video(source, out, [turned[2], reframe()]).get("notice") is None


def test_together_with_anonymizing_silences_time_and_frames(tmp_path):
    source, out = face_video(tmp_path / "in.mp4", "20+110*t", 4), str(tmp_path / "out.mp4")
    progress = []
    hide = {"procedure": "anonymize", "params": {"plates": False}}
    both = process_video(source, out, [hide, reframe()], progress.append)
    assert "were hidden" in both["notice"] and "No face" not in both["notice"] and both["unused_ops"] == 0
    hidden = frames_of(out)
    process_video(source, out, [reframe()])  # the camera does the same, with the face in sight
    for blurred, clear in zip(hidden[::5], frames_of(out)[::5]):
        [found] = detect(clear, [FACES])
        x0, y0, x1, y1 = map(int, found.box)
        assert detail(blurred[y0:y1, x0:x1]) < detail(clear[y0:y1, x0:x1]) / 2
    assert progress == sorted(progress) and progress[-1] == 100
    times = [{"procedure": "trim", "params": {"start": 1, "end": 3}}, {"procedure": "speed", "params": {"factor": 2}}]
    result = process_video(source, out, [*times, {"procedure": "remove_silences"}, reframe("4:5")])
    assert result["duration"] == pytest.approx(1, abs=0.1) and (result["width"], result["height"]) == (288, 360)
    assert result["unused_ops"] == 1  # no pauses
    frames = process_video(source, str(tmp_path / "f"),
                           [reframe("16:9"), {"procedure": "extract_frames", "params": {"count": 2}}])
    assert frames["unused_ops"] == 1


def test_portrait_phone_video(tmp_path):
    # recorded on its side with a rotation: shown as 360x640 with an upright face at the bottom
    upright, side = tmp_path / "upright.mp4", tmp_path / "side.mp4"
    source, phone = face_video(upright, "100", 1, size=(360, 640), y="440"), str(tmp_path / "phone.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", source, "-vf", "transpose=clock", "-crf", "16", str(side)], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-display_rotation", "90", "-i", str(side), "-c", "copy", phone], check=True)
    result = process_video(phone, str(tmp_path / "out.mp4"), [reframe("16:9")])
    assert (result["width"], result["height"]) == (360, 202)
    face_places(str(tmp_path / "out.mp4"))


def test_only_one_reframe(sample_video, tmp_path):
    with pytest.raises(InvalidReframe):
        process_video(sample_video, str(tmp_path / "out.mp4"), [reframe(), reframe("1:1")])


def test_preview(tmp_path):
    source = face_video(tmp_path / "in.mp4", "20+100*t", 5)
    result = process_video(source, str(tmp_path / "out.mp4"), [reframe()], preview=True)
    assert result["duration"] == pytest.approx(3, abs=0.1) and result["width"] == 202
