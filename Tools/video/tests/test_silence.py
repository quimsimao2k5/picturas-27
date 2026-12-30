"""Silence removal: pure rules, then real FFmpeg cuts checked for A/V sync."""
import json
import subprocess
from pathlib import Path

import numpy as np
import pytest

import silence
from silence import InvalidSilence, find_pauses, kept_frames, remove_silences, validate_params
from video_processor import probe, process_video, split_stages

BALANCED = validate_params({})


def levels(*parts):
    """[(seconds, dB), ...] as one level per 10 ms."""
    return [db for seconds, db in parts for _ in range(round(seconds * 100))]


def talk_video(path, on, seconds, fps="25", offset=None):
    """White picture and a tone while `on`, black and mute otherwise.

    `on` is a list of [start, end] or an ffmpeg expression of t.
    """
    active = on if isinstance(on, str) else "+".join(f"between(t,{a},{b - 1e-4:.4f})" for a, b in on)
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "lavfi", "-i", f"color=black:size=64x48:rate={fps}:duration={seconds}"]
    if offset:
        cmd += ["-itsoffset", str(offset)]
    cmd += ["-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:duration={seconds}",
            "-vf", f"drawbox=color=white:t=fill:enable='{active}'",
            # volume works per audio frame: small frames give sharp edges
            "-af", f"asetnsamples=48,volume='if({active},1,0)':eval=frame",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(path)]
    subprocess.run(cmd, check=True)
    return str(path)


def picture_and_sound(path, fps):
    """Per frame: is the picture white, is there sound (RMS over the frame)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=1:1", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], check=True, capture_output=True).stdout
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "48000",
                          "-f", "s16le", "-"], check=True, capture_output=True).stdout
    size = round(48000 / fps)
    sound = np.frombuffer(pcm, np.int16)[:len(pcm) // 2 // size * size].reshape(-1, size) / 32768
    return np.frombuffer(raw, np.uint8) > 128, np.sqrt((sound ** 2).mean(axis=1)) > 0.02


def edges(flags):
    return np.flatnonzero(np.diff(flags.astype(int)))


def streams(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-count_frames",
                          "-show_streams", path], check=True, capture_output=True).stdout
    return {s["codec_type"]: s for s in json.loads(out)["streams"]}


@pytest.mark.parametrize("params", [
    [], {"threshold": -61}, {"threshold": "-35"}, {"minPause": 0.2}, {"minPause": True},
    {"margin": 1001}, {"margin": float("nan")}, {"music": "yes"},
])
def test_invalid_options(params):
    with pytest.raises(InvalidSilence):
        validate_params(params)


def test_margin_is_kept_around_speech():
    pauses, reason = find_pauses(levels((10, -10), (2, -80), (3, -10)), 15, BALANCED)
    assert reason is None
    assert pauses == [pytest.approx((10.15, 11.85))]


def test_minimum_counts_after_the_margins():
    assert find_pauses(levels((5, -10), (0.8, -80), (5, -10)), 10.8, BALANCED) == ([], "no_pauses")


def test_click_inside_a_pause_does_not_split_it():
    pauses, _ = find_pauses(levels((2, -10), (1, -80), (0.05, -5), (1, -80), (2, -10)), 6.05, BALANCED)
    assert pauses == [pytest.approx((2.15, 3.90))]


def test_mostly_silent_is_not_cut():
    assert find_pauses(levels((9.8, -80), (0.2, -10)), 10, BALANCED) == ([], "mostly_silent")


def test_kept_frames_and_preview_limit():
    assert kept_frames([(0, 1), (2, 3)], 100, 25) == [(25, 50), (75, 100)]
    assert kept_frames([(0, 1), (2, 3)], 100, 25, limit=1.2) == [(25, 50), (75, 80)]
    assert kept_frames([(3, 4.02)], 100, 25) == [(0, 75)]


@pytest.mark.parametrize("fps", ["25", "30000/1001"])
def test_cuts_keep_picture_and_sound_together(tmp_path, fps):
    on = [(0, 2), (4, 5), (7, 9)]
    source = talk_video(tmp_path / "in.mp4", on, 10, fps)
    before = Path(source).read_bytes()
    out, progress = tmp_path / "out.mp4", []
    result = remove_silences(source, str(out), probe(source), {}, progress.append)

    assert result["cuts"] == 3 and result["reason"] is None
    # 10 s minus three pauses (2, 2 and 1 s) that keep 150 ms on each side
    assert probe(str(out))["duration"] == pytest.approx(10 - 1.7 - 1.7 - 0.7, abs=0.1)
    picture, sound = picture_and_sound(str(out), probe(str(out))["fps"])
    assert len(edges(picture)) == len(edges(sound)) == 5
    assert np.abs(edges(picture) - edges(sound)).max() <= 1
    assert progress[-1] == 100 and progress == sorted(progress)
    assert Path(source).read_bytes() == before
    assert sorted(p.name for p in tmp_path.iterdir()) == ["in.mp4", "out.mp4"]


def test_audio_that_starts_late_stays_in_sync(tmp_path):
    # Sound runs 1 s behind the picture in the source: the cut must not hide that second.
    source = talk_video(tmp_path / "in.mp4", [(0, 2), (4, 6)], 7, offset=1)
    out = tmp_path / "out.mp4"
    remove_silences(source, str(out), probe(source), {}, lambda _: None)
    _, before = picture_and_sound(source, 25)
    picture, sound = picture_and_sound(str(out), 25)
    assert edges(before)[0] >= 23
    assert edges(sound)[0] == pytest.approx(edges(before)[0], abs=1)


def test_preview_stops_at_the_limit(tmp_path):
    source = talk_video(tmp_path / "in.mp4", [(0, 2), (4, 8)], 8)
    out = tmp_path / "out.mp4"
    remove_silences(source, str(out), probe(source), {}, lambda _: None, limit=3)
    assert probe(str(out))["duration"] == pytest.approx(3, abs=0.06)
    assert int(streams(str(out))["video"]["nb_read_frames"]) == 75


def test_hundreds_of_cuts(tmp_path):
    # More than the 100 terms ffmpeg 7 accepts in one expression.
    source = talk_video(tmp_path / "in.mp4", "lt(mod(t,1),0.2999)", 150, fps="10")
    out = tmp_path / "out.mp4"
    result = remove_silences(source, str(out), probe(source), {"minPause": 0.3, "margin": 0}, lambda _: None)
    assert result["cuts"] == 150
    found = streams(str(out))
    assert float(found["video"]["duration"]) == pytest.approx(float(found["audio"]["duration"]), abs=0.15)
    assert probe(str(out))["duration"] == pytest.approx(150 * 0.3, abs=0.5)


def test_nothing_to_cut_gives_the_reason_and_no_file(silent_video, sample_video, tmp_path):
    for source, reason in [(silent_video, "no_audio"), (sample_video, "no_pauses")]:
        out = tmp_path / "out.mp4"
        result = remove_silences(source, str(out), probe(source), {}, lambda _: None)
        assert result == {"cuts": 0, "removed": 0.0, "reason": reason}
        assert not out.exists()


def test_failure_leaves_no_files(sample_video, tmp_path, monkeypatch):
    monkeypatch.setattr(silence, "cut_graph", lambda *_: "[0:v:0]nosuchfilter[v]")
    monkeypatch.setattr(silence, "find_pauses", lambda *_: ([(1, 2)], None))
    out = tmp_path / "out.mp4"
    with pytest.raises(RuntimeError, match="Could not remove silences"):
        remove_silences(sample_video, str(out), probe(sample_video), {}, lambda _: None)
    assert [p.name for p in tmp_path.iterdir()] == ["sample.mp4"]


# --- inside the pipeline ---

def tool(procedure, **params):
    return {"procedure": procedure, "params": params}


SILENCES, BRIGHT = tool("remove_silences"), tool("brightness", brightness=1.2)


def test_stages_cut_first_and_share_one_effects_pass():
    trim, border, subtitles = tool("trim", start=0, end=1), tool("border"), tool("subtitles")
    assert split_stages([BRIGHT, trim, SILENCES, border]) == [[trim], SILENCES, [BRIGHT, border]]
    assert split_stages([BRIGHT, SILENCES]) == [SILENCES, [BRIGHT]]
    # captions are drawn on the picture: what comes before and after them stays there
    assert split_stages([BRIGHT, subtitles, border, SILENCES]) == [[BRIGHT], subtitles, SILENCES, [border]]
    assert split_stages([subtitles, trim]) == [[], subtitles, [trim]]


@pytest.mark.parametrize("tools, expected", [
    ([SILENCES], 5.3),                                        # two pauses of 1.7 s and 1 s of 0.7
    ([BRIGHT, SILENCES, tool("rotate", degrees=90)], 5.3),
    ([tool("trim", start=0, end=5), SILENCES], 3.3),          # times of the original video
    ([SILENCES, tool("trim", start=0, end=3)], 3),            # times after the cut
    ([SILENCES, tool("speed", factor=2)], 2.65),
])
def test_order_in_the_pipeline(tmp_path, tools, expected):
    source = talk_video(tmp_path / "in.mp4", [(0, 2), (4, 5), (7, 8.6)], 8.7)
    out, progress = str(tmp_path / "out.mp4"), []
    result = process_video(source, out, tools, progress.append)
    assert result["duration"] == pytest.approx(expected, abs=0.12)
    assert result["video_codec"] == "h264" and result["has_audio"]
    assert "shorter" in result["notice"]
    assert progress[-1] == 100 and progress == sorted(progress)
    assert (result["width"], result["height"]) == ((48, 64) if len(tools) == 3 else (64, 48))


@pytest.mark.parametrize("tools", [[SILENCES], [BRIGHT, SILENCES], [SILENCES, tool("speed", factor=2)]])
@pytest.mark.parametrize("on", [[(0, 1), (3, 12)], [(0, 12)]], ids=["pauses", "no pauses"])
def test_preview_is_the_start_of_the_result(tmp_path, tools, on):
    source = talk_video(tmp_path / "in.mp4", on, 12)
    result = process_video(source, str(tmp_path / "out.mp4"), tools, preview=True)
    assert result["duration"] == pytest.approx(3, abs=0.12)
    assert ("No pauses" in result["notice"]) == (len(on) == 1)


@pytest.mark.parametrize("tools", [[SILENCES], [SILENCES, BRIGHT], [BRIGHT, SILENCES, SILENCES]])
def test_nothing_to_cut_still_gives_an_mp4(tmp_path, tools):
    source = str(tmp_path / "in.webm")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=65x49:rate=25:duration=2",
                    "-c:v", "libvpx", source], check=True)
    result = process_video(source, str(tmp_path / "out.mp4"), tools)
    assert (result["video_codec"], result["width"], result["height"]) == ("h264", 66, 50)
    assert result["duration"] == pytest.approx(2, abs=0.1)
    assert "no sound" in result["notice"]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["in.webm", "out.mp4"]


def test_odd_sizes_can_be_cut(tmp_path):
    source = str(tmp_path / "in.webm")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=65x49:rate=25:duration=6",
                    "-f", "lavfi", "-i", "sine=duration=6", "-af", "volume='lt(t,2)+gt(t,4)':eval=frame",
                    "-c:v", "libvpx", "-c:a", "libopus", source], check=True)
    result = process_video(source, str(tmp_path / "out.mp4"), [SILENCES])
    assert (result["width"], result["height"]) == (66, 50)
    assert result["duration"] == pytest.approx(4.3, abs=0.15)


def test_frames_are_extracted_from_the_cut_video(tmp_path):
    source = talk_video(tmp_path / "in.mp4", [(0, 2), (4, 6)], 6)
    out = tmp_path / "frames"
    result = process_video(source, str(out), [SILENCES, tool("extract_frames", mode="count", count=4, format="png")])
    assert len(result["frames"]) == 4 and "shorter" in result["notice"]


def test_invalid_options_stop_the_pipeline(sample_video, tmp_path):
    with pytest.raises(InvalidSilence):
        process_video(sample_video, str(tmp_path / "out.mp4"), [tool("remove_silences", threshold=0)])
    assert not (tmp_path / "out.mp4").exists()
