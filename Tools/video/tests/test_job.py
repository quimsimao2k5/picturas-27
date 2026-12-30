"""The child process that runs a job: answers, limits, cancellation and crashes."""
import json
import os
import signal
import subprocess
import time
from types import SimpleNamespace

import pytest

import job
import video
from job import CODES, Job, time_limit


def request(source, out, *tools, preview=False):
    return {"input": str(source), "output": str(out), "tools": list(tools), "preview": preview}


def follow(running, until=None, timeout=60):
    """Events until the job ends, or until `until(events)`."""
    events, end = [], time.monotonic() + timeout
    while not running.finished and time.monotonic() < end:
        events += running.events()
        if until and until(events):
            return events
        time.sleep(0.02)
    assert running.finished
    return events


SLOW = {"procedure": "speed", "params": {"factor": 0.25}}  # 16 s of output: time to interrupt it


@pytest.fixture
def slow_job(sample_video, tmp_path):
    out = tmp_path / "out" / "slow.mp4"
    running = Job(request(sample_video, out, SLOW, {"procedure": "remove_silences"}, SLOW), limit=60)
    yield running, out
    running.close()


def group_is_gone(running):
    try:
        os.killpg(running._process.pid, 0)
    except ProcessLookupError:
        return True
    return False


def test_progress_then_result(sample_video, tmp_path):
    out = tmp_path / "out.mp4"
    events = follow(Job(request(sample_video, out, {"procedure": "trim", "params": {"start": 0, "end": 1}}), 60))
    assert [e["event"] for e in events[-2:]] == ["progress", "result"]
    assert events[-2]["percent"] == 100
    assert events[-1]["result"]["duration"] == pytest.approx(1, abs=0.1) and out.exists()


@pytest.mark.parametrize("tool, code", [
    ({"procedure": "trim", "params": {"start": 3, "end": 1}}, "invalid_trim"),
    ({"procedure": "speed", "params": {"factor": 9}}, "invalid_speed"),
    ({"procedure": "remove_silences", "params": {"threshold": 1}}, "invalid_silence"),
    ({"procedure": "people_ai"}, "unsupported_effect"),
    ({"procedure": "extract_frames", "params": {"count": 0}}, "error_processing"),
])
def test_errors_keep_their_code(sample_video, tmp_path, tool, code):
    events = follow(Job(request(sample_video, tmp_path / "out.mp4", tool), 60))
    assert [e["code"] for e in events] == [CODES[code]] and events[0]["message"]


def test_stop_ends_everything_and_leaves_no_files(slow_job):
    running, out = slow_job
    follow(running, until=lambda events: len(events) > 3)
    running.stop()
    events = follow(running, timeout=job.STOP_GRACE + 2)
    assert all(e["event"] == "progress" for e in events)
    assert group_is_gone(running)
    assert list(out.parent.iterdir()) == []


def test_a_job_that_ignores_the_stop_is_killed(slow_job, monkeypatch):
    monkeypatch.setattr(job, "STOP_GRACE", 0.5)
    running, _ = slow_job
    follow(running, until=lambda events: events)
    os.kill(running._process.pid, signal.SIGSTOP)
    running.stop()
    follow(running, timeout=5)
    assert group_is_gone(running)


def test_time_limit_is_reported(slow_job):
    running, out = slow_job
    follow(running, until=lambda events: events)
    running.deadline = time.monotonic()
    events = follow(running, timeout=10)
    assert events[-1]["code"] == CODES["timeout"]
    assert list(out.parent.iterdir()) == []


def test_a_killed_job_is_reported(slow_job):
    # what the kernel does when the container runs out of memory
    running, _ = slow_job
    follow(running, until=lambda events: events)
    os.kill(running._process.pid, signal.SIGKILL)
    events = follow(running, timeout=5)
    assert events[-1]["code"] == CODES["crashed"]
    assert group_is_gone(running)


def test_time_limit_grows_with_the_video():
    def limit(seconds, width, height):
        return time_limit({"duration": seconds, "width": width, "height": height}, 7200)
    assert limit(10, 320, 240) == 640
    assert limit(600, 1920, 1080) == 600 + 4 * 600 * 2.25
    assert limit(600, 3840, 2160) == 7200


# --- the worker, with a fake RabbitMQ ---

class Broker:
    """Channel and connection in one; `inbox` holds what process_data_events delivers."""

    def __init__(self):
        self.sent, self.acked, self.consumers, self.inbox, self.tag = [], [], {}, [], 0

    def channel(self):
        return self

    def basic_qos(self, prefetch_count):
        assert prefetch_count == 1

    def queue_declare(self, queue, exclusive):
        return SimpleNamespace(method=SimpleNamespace(queue="control"))

    def queue_bind(self, queue, exchange):
        assert exchange == "picturas_control"

    def basic_consume(self, queue, on_message_callback, auto_ack=False):
        self.consumers[queue] = on_message_callback

    def basic_ack(self, delivery_tag):
        self.acked.append(delivery_tag)

    def basic_publish(self, exchange, routing_key, body):
        self.sent.append((routing_key, json.loads(body)))

    def process_data_events(self, time_limit):
        time.sleep(0.02)
        while self.inbox:
            queue, body = self.inbox.pop(0)
            self.tag += 1
            method = SimpleNamespace(delivery_tag=self.tag, redelivered=False)
            self.consumers[queue](self, method, None, body if isinstance(body, bytes) else json.dumps(body).encode())

    def replies(self):
        return [msg for queue, msg in self.sent if queue == "project_queue"]


@pytest.fixture
def worker(tmp_path, monkeypatch):
    monkeypatch.setattr(video, "ALIVE_FILE", tmp_path / "alive")
    created = video.VideoWorker(Broker())
    yield created
    if created._job:
        created._job.close()


def message(source, out, *tools, msg_id="m1", procedure="video"):
    return "video_fast_queue", {"messageId": msg_id, "procedure": procedure, "parameters": {
        "inputImageURI": str(source), "outputImageURI": str(out), "tools": list(tools),
        "progress": {"user": "u", "projectId": "p", "imgId": "i"}}}


def steps(worker, until, timeout=60):
    end = time.monotonic() + timeout
    while not until() and time.monotonic() < end:
        worker.step()
    assert until()


def test_worker_replies_then_acknowledges(worker, sample_video, tmp_path):
    broker = worker._connection
    broker.inbox.append(message(sample_video, tmp_path / "out.mp4", {"procedure": "remove_silences"}))
    steps(worker, lambda: broker.acked)
    [reply] = broker.replies()
    assert (reply["status"], reply["correlationId"], reply["output"]["type"]) == ("success", "m1", "video")
    progress = [msg for queue, msg in broker.sent if queue == "ws_queue"]
    assert "No pauses" in progress[-1]["notice"] and progress[-1]["percent"] == 100
    assert video.ALIVE_FILE.exists()


def test_worker_reports_unreadable_videos(worker, tmp_path):
    broker = worker._connection
    (tmp_path / "bad.mp4").write_bytes(b"not a video")
    broker.inbox += [("video_fast_queue", b"{"), message(tmp_path / "bad.mp4", tmp_path / "out.mp4")]
    steps(worker, lambda: len(broker.acked) == 2)
    assert [r["error"]["code"] for r in broker.replies()] == [CODES["invalid_video"]]


def test_cancelling_the_running_job_and_one_in_the_queue(worker, sample_video, tmp_path):
    broker = worker._connection
    broker.inbox.append(message(sample_video, tmp_path / "a.mp4", SLOW))
    steps(worker, lambda: any(queue == "ws_queue" for queue, _ in broker.sent))
    broker.inbox += [("control", b"nonsense"), ("control", {"cancel": ["m1", "m2"]})]
    steps(worker, lambda: broker.acked, timeout=job.STOP_GRACE + 2)
    broker.inbox += [message(sample_video, tmp_path / "b.mp4", SLOW, msg_id="m2")]
    steps(worker, lambda: len(broker.acked) == 2)
    assert broker.replies() == []
    assert not (tmp_path / "a.mp4").exists() and not (tmp_path / "b.mp4").exists()
