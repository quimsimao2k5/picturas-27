"""End-to-end checks of video queues and silence removal against a running app.

    docker compose up -d --build
    pip install -r tests/e2e/requirements.txt      # also needs ffmpeg on the PATH
    python -m pytest -q tests/e2e
"""
from pathlib import Path

import pytest

from conftest import ffmpeg, info

SAMPLES = Path(__file__).parents[2] / "samples" / "video"
SPOKEN = "lt(t,2)+between(t,4,6)+gt(t,8)"  # two pauses of 2 s in 10 s


@pytest.fixture(scope="module")
def media(tmp_path_factory):
    folder = tmp_path_factory.mktemp("media")
    picture = ["-f", "lavfi", "-i", "testsrc=size=320x240:rate=25:duration=10"]
    ffmpeg(*picture, "-f", "lavfi", "-i", "sine=duration=10", "-af", f"volume='{SPOKEN}':eval=frame",
           "-pix_fmt", "yuv420p", "-c:a", "aac", folder / "pauses.mp4")
    ffmpeg(*picture, "-pix_fmt", "yuv420p", folder / "mute.mp4")
    ffmpeg("-f", "lavfi", "-i", "testsrc=size=320x240", "-frames:v", "1", folder / "image.png")
    return folder


def seconds(stream):
    return float(stream["duration"])


def test_silences_in_a_batch_with_images(new_user, media, tmp_path):
    user = new_user()
    pauses, mute, image = (user.upload(media / name) for name in ("pauses.mp4", "mute.mp4", "image.png"))
    user.add("brightness", brightness=1.2)
    user.add("remove_silences", threshold=-35, minPause=0.7, margin=150, music=False)

    preview = info(user.preview(pauses), tmp_path)
    assert seconds(preview["video"]) == pytest.approx(3, abs=0.12)
    assert user.notices() == ["Found 2 pauses: the video gets 3.4 s shorter."]

    results = user.apply(steps=3)
    cut, same, picture = (info(results[item][0], tmp_path) for item in (pauses, mute, image))
    assert seconds(cut["video"]) == pytest.approx(6.6, abs=0.12)
    assert abs(seconds(cut["video"]) - seconds(cut["audio"])) <= 0.05
    assert seconds(same["video"]) == pytest.approx(10, abs=0.1)
    assert picture["video"]["codec_name"] == "png"
    assert sorted(user.notices()) == ["Found 2 pauses: the video gets 3.4 s shorter.",
                                      "This video has no sound, so there are no silences to remove."]


def test_frames_come_from_the_shortened_video(new_user, media, tmp_path):
    user = new_user()
    video = user.upload(media / "pauses.mp4")
    user.add("extract_frames", mode="count", count=3, format="png")
    user.add("remove_silences")
    frames = user.apply(steps=1)[video]
    assert [info(frame, tmp_path)["video"]["width"] for frame in frames] == [320] * 3
    assert "shorter" in user.notices()[0]


def test_invalid_options_are_refused_when_saving(new_user):
    user = new_user()
    assert "threshold" in user.add("remove_silences", expect=400, threshold=5, minPause=0.7).text
    assert "all videos" in user.add("remove_silences", expect=400, imgId="x").text


def test_quick_edit_does_not_wait_for_subtitles(new_user, tmp_path):
    captions, quick = new_user(), new_user()
    captions.upload(SAMPLES / "speech_mandela_177s_1080p.webm")
    captions.add("subtitles")
    video = quick.upload(SAMPLES / "sample_10s_720p.mp4")
    quick.add("brightness", brightness=1.2)

    captions.request_apply()
    captions.wait(lambda: captions.named("video-progress"), "process-error")
    result = info(quick.apply(steps=1)[video][0], tmp_path)
    assert seconds(result["video"]) == pytest.approx(10, abs=0.15)
    assert not captions.named("process-update"), "the captions ended first: nothing was proven"
    captions.wait(lambda: captions.named("process-update"), "process-error")
