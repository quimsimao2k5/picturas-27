"""End-to-end checks of hiding faces and licence plates."""
import json
import subprocess
from pathlib import Path

import pytest

from conftest import ffmpeg, info

PLATE = Path(__file__).parents[2] / "Tools" / "video" / "tests" / "data" / "plate.jpg"
AREA = "crop=88:40:492:334"  # the licence plate in that 640x486 photo


@pytest.fixture(scope="session")
def car(tmp_path_factory):
    """Two seconds of the photo, with sound."""
    path = tmp_path_factory.mktemp("car") / "car.mp4"
    ffmpeg("-loop", 1, "-framerate", 25, "-t", 2, "-i", PLATE, "-f", "lavfi", "-i", "sine=duration=2",
           "-crf", 16, "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", path)
    return path


def detail(content, tmp_path):
    """Fine detail left in the plate, for each frame."""
    path = tmp_path / "result.bin"
    path.write_bytes(content)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", AREA, "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         check=True, capture_output=True).stdout
    size = 88 * 40
    frames = [raw[i:i + size] for i in range(0, len(raw), size)]
    return [sum(abs(a - b) for a, b in zip(f, f[1:])) / size for f in frames]


def test_hides_the_plate_in_images_and_videos_together(new_user, car, tmp_path):
    user = new_user()
    video, image = user.upload(car), user.upload(PLATE)
    user.add("anonymize", faces=True, plates=True, style="pixelate", strength="high")
    original = detail(PLATE.read_bytes(), tmp_path)[0]

    preview = detail(user.preview(video), tmp_path)
    assert max(preview) < original / 2

    results = user.apply(steps=2)
    frames = detail(results[video][0], tmp_path)
    assert len(frames) == 50 and max(frames) < original / 2
    assert "audio" in info(results[video][0], tmp_path)
    assert max(detail(results[image][0], tmp_path)) < original / 2
    assert "watch the video" in " ".join(user.notices())


def test_nothing_found_in_a_video_is_said_and_given_back(new_user, media):
    user = new_user("free")
    user.upload(media / "mute.mp4")
    user.add("anonymize")
    user.add("brightness", brightness=1.2)
    user.apply(steps=1)
    assert "nothing was hidden" in " ".join(user.notices())
    assert user.operations_left() == 4  # only the brightness


def test_cancelled_while_looking_for_faces(new_user, sample):
    user = new_user("free")
    user.upload(sample)
    user.add("anonymize")
    user.request_apply()
    user.wait(lambda: user.named("video-progress"), "process-error")
    user.cancel()
    assert user.operations_left() == 5


def test_invalid_options_are_refused(new_user):
    user = new_user()
    assert "Choose faces" in user.add("anonymize", expect=400, faces=False, plates=False).text
    assert "style" in user.add("anonymize", expect=400, style="sticker").text
