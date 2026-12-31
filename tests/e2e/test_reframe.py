"""End-to-end checks of reframing."""
from pathlib import Path

import pytest

from conftest import ffmpeg, info

FACE = Path(__file__).parents[2] / "Tools" / "video" / "tests" / "data" / "face.jpg"


@pytest.fixture(scope="session")
def walk(tmp_path_factory):
    """walk.mp4: a face that crosses the picture in 4 s, with sound; person.png: it, at the right."""
    folder = tmp_path_factory.mktemp("walk")
    scene = ["-f", "lavfi", "-i", "color=gray:size=640x360:rate=25:duration=4", "-loop", 1, "-framerate", 25, "-t", 4, "-i", FACE]
    ffmpeg(*scene, "-f", "lavfi", "-i", "sine=duration=4", "-filter_complex",
           "[1]scale=-2:160[f];[0][f]overlay=x='20+110*t':y=100[v]", "-map", "[v]", "-map", "2:a",
           "-pix_fmt", "yuv420p", "-c:a", "aac", folder / "walk.mp4")
    ffmpeg(*scene, "-filter_complex", "[1]scale=-2:160[f];[0][f]overlay=x=480:y=100", "-frames:v", 1, folder / "person.png")
    return folder


def size(streams):
    return streams["video"]["width"], streams["video"]["height"]


def test_reframes_images_and_videos_together(new_user, walk, tmp_path):
    user = new_user()
    video, image = user.upload(walk / "walk.mp4"), user.upload(walk / "person.png")
    user.add("reframe", format="9:16")
    assert size(info(user.preview(video), tmp_path)) == (202, 360)

    results = user.apply(steps=2)
    streams = info(results[video][0], tmp_path)
    assert size(streams) == (202, 360) and "audio" in streams
    assert float(streams["video"]["duration"]) == pytest.approx(4, abs=0.1)
    assert size(info(results[image][0], tmp_path)) == (202, 360)
    assert user.notices() == []


def test_without_faces_the_user_is_told(new_user, media, tmp_path):
    user = new_user("free")
    video = user.upload(media / "mute.mp4")
    user.add("reframe", format="1:1")
    assert size(info(user.apply(steps=1)[video][0], tmp_path)) == (240, 240)
    assert "around its centre" in " ".join(user.notices())
    assert user.operations_left() == 4


def test_the_same_format_is_given_back(new_user, walk):
    user = new_user("free")
    user.upload(walk / "walk.mp4")
    user.add("reframe", format="16:9")
    user.add("brightness", brightness=1.2)
    user.apply(steps=1)
    assert "already has the chosen format" in " ".join(user.notices())
    assert user.operations_left() == 4  # only the brightness


def test_invalid_options_are_refused(new_user):
    user = new_user()
    assert "format" in user.add("reframe", expect=400, format="4:3").text
    user.add("reframe", format="1:1")
    assert "Only one" in user.add("reframe", expect=400, format="4:5").text
