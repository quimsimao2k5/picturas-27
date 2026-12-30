"""End-to-end checks of cancelling, failures, the daily quota and premium priority."""
import time

import pytest

from conftest import info

SAMPLE_EFFECTS = [("brightness", {"brightness": 1.2}), ("contrast", {"contrastFactor": 1.2}),
                  ("saturation", {"saturationFactor": 1.2})]


def test_cancel_stops_the_worker_and_gives_the_operations_back(new_user, sample, tmp_path):
    user, other = new_user("free"), new_user()
    video = user.upload(sample)
    for name, params in SAMPLE_EFFECTS:
        user.add(name, **params)
    short = other.upload(sample)
    other.add("trim", start=0, end=1, imgId=short)
    assert user.operations_left() == 5

    user.request_apply()
    user.wait(lambda: user.named("video-progress"), "process-error")
    assert user.operations_left() == 2
    user.cancel()
    assert user.operations_left() == 5

    # the only worker of the queue is free again long before the 10 s video would end
    start = time.monotonic()
    other.apply(steps=1)
    assert time.monotonic() - start < 8
    assert not user.named("process-update") and not user.named("process-error")

    result = info(user.apply(steps=1)[video][0], tmp_path)
    assert float(result["video"]["duration"]) == pytest.approx(10, abs=0.15)
    assert user.operations_left() == 2
    user.cancel()  # too late: the results were delivered
    assert user.operations_left() == 2


def test_a_failed_video_is_given_back_and_the_others_are_delivered(new_user, media):
    user = new_user("free")
    fails, works = user.upload(media / "pauses.mp4"), user.upload(media / "mute.mp4")
    user.add("remove_silences")
    user.add("trim", start=0, end=9, imgId=fails)  # it has only 6.6 s after the cuts
    user.request_apply()
    user.wait(lambda: user.named("process-update") and user.named("process-error"), None)
    assert "pauses.mp4: Trim" in str(user.named("process-error")[0])
    assert user.operations_left() == 5  # 2 of the failed one, 1 because the other has no silences
    assert list(user.results()) == [works]


def test_premium_goes_first_in_a_busy_queue(new_user, sample):
    free, premium = [new_user("free") for _ in range(4)], new_user()
    for user in [*free, premium]:
        video = user.upload(sample)
        user.add("trim", start=0, end=3, imgId=video)
        user.add("brightness", brightness=1.2)
    for user in [*free, premium]:
        user.request_apply()
    for user in [*free, premium]:
        user.wait(lambda: user.named("process-update"), "process-error")
    ended = [user.time_of("process-update") for user in free]
    assert premium.time_of("process-update") < sorted(ended)[2]
