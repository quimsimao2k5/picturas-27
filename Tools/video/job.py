"""One video job in a process of its own, supervised by the worker.

The worker must keep talking to RabbitMQ while a video is processed for minutes,
and must be able to stop it (cancelled, over its time limit) or outlive it (out of
memory). So `Job` runs this same file as a child process, in its own process group
together with the ffmpeg processes it starts. The child reads the request from
stdin and answers with one JSON event per line on stdout.
"""
import json
import os
import queue
import signal
import subprocess
import sys
import threading
import time

CODES = {
    "wrong_procedure": 2000,
    "error_processing": 2001,
    "unsupported_effect": 2002,
    "invalid_trim": 2003,
    "invalid_video": 2004,
    "invalid_speed": 2005,
    "invalid_silence": 2006,
    "timeout": 2007,
    "crashed": 2008,
    # 2009: no worker could finish it (projects/utils/project_msg.js)
    "invalid_anonymization": 2010,
    "invalid_reframe": 2011,
}

STOP_GRACE = 5  # s between asking a job to stop and killing it


def time_limit(info, longest):
    """Seconds a job may take: generous, it only exists to free a stuck worker.

    Ten minutes cover the download of the speech model; the rest grows with the
    amount of picture, up to `longest`.
    """
    hd_frames = max(1.0, info["width"] * info["height"] / (1280 * 720))
    return min(longest, 600 + 4 * info["duration"] * hd_frames)


class Job:
    """A running child process. `events()` never blocks."""

    def __init__(self, request, limit):
        self.deadline = time.monotonic() + limit
        self.finished = False
        self._answered = False
        self._kill_at = None
        self._timed_out = False
        self._lines = queue.Queue()
        self._process = subprocess.Popen(
            [sys.executable, "-u", os.path.abspath(__file__)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, start_new_session=True,
        )
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()
        try:
            self._process.stdin.write(json.dumps(request).encode())
            self._process.stdin.close()
        except BrokenPipeError:
            pass  # it died at once: reported as a crash

    def _read(self):
        for line in self._process.stdout:
            self._lines.put(line)

    def _signal(self, number):
        try:
            os.killpg(self._process.pid, number)
        except ProcessLookupError:
            pass

    def stop(self):
        """Asks the job to clean up and leave; `events` kills it if it does not."""
        if self._kill_at is None:
            self._kill_at = time.monotonic() + STOP_GRACE
            self._signal(signal.SIGTERM)

    def close(self):
        """Stops the job and waits for it."""
        self.stop()
        while not self.finished:
            self.events()
            time.sleep(0.05)

    def events(self):
        """New events. The last one is a `result` or an `error`, unless it was stopped."""
        now = time.monotonic()
        if self._kill_at is None and now > self.deadline:
            self._timed_out = True
            self.stop()
        if self._kill_at is not None and now > self._kill_at:
            self._signal(signal.SIGKILL)

        ended = self._process.poll() is not None
        if ended:
            self._signal(signal.SIGKILL)  # an ffmpeg left behind would keep the pipe open
            self._reader.join()
        events = []
        while not self._lines.empty():
            events.append(json.loads(self._lines.get()))
        self._answered = self._answered or any(e["event"] != "progress" for e in events)
        if ended and not self.finished:
            self.finished = True
            if self._timed_out and not self._answered:
                events.append(_error("timeout", "The video took too long to process and was stopped"))
            elif self._kill_at is None and not self._answered:
                events.append(_error("crashed", "Processing stopped unexpectedly: the video may need more "
                                                "memory than available"))
        return events


def _error(name, message):
    return {"event": "error", "code": CODES[name], "message": message}


def main():
    # Libraries may print: only events go to the real stdout.
    out = os.fdopen(os.dup(1), "w", buffering=1)
    os.dup2(2, 1)
    # A polite stop unwinds the stack, which kills ffmpeg and deletes temporary files.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))

    def send(event, **data):
        out.write(json.dumps({"event": event, **data}) + "\n")

    request = json.load(sys.stdin)
    from effects import UnsupportedEffect
    from silence import InvalidSilence
    from vision.hide import InvalidAnonymization
    from vision.reframe import InvalidReframe
    from video_processor import InvalidSpeed, InvalidTrim, InvalidVideo, process_video

    names = {UnsupportedEffect: "unsupported_effect", InvalidTrim: "invalid_trim",
             InvalidSpeed: "invalid_speed", InvalidVideo: "invalid_video", InvalidSilence: "invalid_silence",
             InvalidAnonymization: "invalid_anonymization", InvalidReframe: "invalid_reframe"}
    try:
        result = process_video(request["input"], request["output"], request["tools"],
                               preview=request["preview"],
                               progress_cb=lambda percent: send("progress", percent=percent))
        send("result", result=result)
    except Exception as error:  # noqa: BLE001 - any other failure is reported
        out.write(json.dumps(_error(names.get(type(error), "error_processing"), str(error))) + "\n")


if __name__ == "__main__":
    main()
