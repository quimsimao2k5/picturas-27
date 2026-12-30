"""A PictuRAS user for the end-to-end tests: public API and WebSocket events only."""
import json
import os
import subprocess
import threading
import time
import uuid
from pathlib import Path

import pytest
import requests
import socketio
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE = os.getenv("PICTURAS_URL", "https://localhost:8080")
API = f"{BASE}/api-gateway"
PASSWORD = "E2e-tests-1!"
TIMEOUT = 600  # s: the first transcription also downloads the speech model


class User:
    def __init__(self, kind):
        self.http = requests.Session()
        self.http.verify = False
        self.email = f"e2e-{uuid.uuid4().hex[:12]}@picturas.test"
        self.kind, self.uid, self.pid = kind, None, None
        self.sio = socketio.Client(ssl_verify=False)
        self.events, self.changed = [], threading.Condition()

    def call(self, method, path, expect=None, **options):
        if self.pid and method != "GET":
            version = self.http.get(f"{API}/projects/{self.uid}/{self.pid}", timeout=30).json()["version"]
            options["headers"] = {"X-Project-Version": str(version)}
        response = self.http.request(method, API + path, timeout=120, **options)
        if expect:
            assert response.status_code == expect, response.text[:300]
        else:
            assert response.ok, f"{method} {path}: {response.status_code} {response.text[:300]}"
        return response

    def start(self):
        self.call("POST", "/users/", json={"name": "E2E", "email": self.email, "password": PASSWORD, "type": self.kind})
        login = self.call("POST", f"/users/{self.email}/login", json={"password": PASSWORD}).json()
        token = login["jwt"] if isinstance(login["jwt"], str) else login["jwt"]["token"]
        self.uid = login["user"]["_id"]
        self.http.headers["Authorization"] = f"Bearer {token}"
        self.pid = self.call("POST", f"/projects/{self.uid}", json={"name": "e2e"}).json()["_id"]
        for name in ("video-progress", "process-update", "process-error", "preview-ready", "preview-error"):
            self.sio.on(name, lambda data=None, name=name: self._record(name, data))
        self.sio.connect(BASE, transports=["websocket"], auth={"token": token}, wait_timeout=30)
        return self

    def stop(self):
        if self.sio.connected:
            self.sio.disconnect()
        if self.pid:
            self.call("DELETE", f"/projects/{self.uid}/{self.pid}")
            self.pid = None
        if self.uid:
            self.call("DELETE", f"/users/{self.uid}")

    def _record(self, name, data):
        with self.changed:
            self.events.append((name, data, time.monotonic()))
            self.changed.notify_all()

    def named(self, name):
        return [data for event, data, _ in self.events if event == name]

    def time_of(self, name):
        return next(at for event, _, at in self.events if event == name)

    def notices(self):
        return [data["notice"] for data in self.named("video-progress") if data.get("notice")]

    def wait(self, ready, error):
        with self.changed:
            assert self.changed.wait_for(lambda: ready() or (error and self.named(error)), TIMEOUT), "timed out"
        assert not (error and self.named(error)), self.named(error)

    def upload(self, path):
        """Returns the id of the new media item."""
        path = Path(path)
        video = path.suffix in (".mp4", ".mov", ".webm")
        mime = {".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm", ".png": "image/png",
                ".jpg": "image/jpeg"}[path.suffix]
        kind = ("video", "video") if video else ("img", "image")
        with open(path, "rb") as f:
            self.call("POST", f"/projects/{self.uid}/{self.pid}/{kind[0]}", files={kind[1]: (path.name, f, mime)})
        return self.call("GET", f"/projects/{self.uid}/{self.pid}").json()["imgs"][-1]["_id"]

    def add(self, procedure, expect=None, **params):
        return self.call("POST", f"/projects/{self.uid}/{self.pid}/tool", expect,
                         json={"procedure": procedure, "params": params})

    def request_apply(self):
        self.events.clear()
        self.call("POST", f"/projects/{self.uid}/{self.pid}/process", json={"runnerUserId": self.uid})

    def apply(self, steps):
        """Applies the pipeline; returns the results as {media id: [content, ...]}."""
        self.request_apply()
        self.wait(lambda: len(self.named("process-update")) >= steps, "process-error")
        return self.results()

    def cancel(self):
        self.call("DELETE", f"/projects/{self.uid}/{self.pid}/process")

    def operations_left(self):
        login = self.http.post(f"{API}/users/{self.email}/login", json={"password": PASSWORD}, timeout=30)
        return login.json()["user"]["remaining_operations"]

    def results(self):
        results = {}
        for item in self.call("GET", f"/projects/{self.uid}/{self.pid}/process/url").json()["imgs"]:
            results.setdefault(str(item["og_img_id"]), []).append(self.download(item["url"]))
        return results

    def preview(self, media):
        self.events.clear()
        self.call("POST", f"/projects/{self.uid}/{self.pid}/preview/{media}", json={"runnerUserId": self.uid})
        self.wait(lambda: self.named("preview-ready"), "preview-error")
        payload = self.named("preview-ready")[0]
        return self.download((json.loads(payload) if isinstance(payload, str) else payload)["imageUrl"])

    def download(self, url):
        response = self.http.get(BASE + url if url.startswith("/") else url, timeout=120)
        response.raise_for_status()
        return response.content


@pytest.fixture
def new_user():
    users = []

    def create(kind="premium"):
        users.append(User(kind))
        return users[-1].start()

    yield create
    for user in users:
        user.stop()


@pytest.fixture(scope="session")
def sample():
    return Path(__file__).parents[2] / "samples" / "video" / "sample_10s_720p.mp4"


@pytest.fixture(scope="session")
def media(tmp_path_factory):
    """pauses.mp4 (two pauses of 2 s in 10 s), mute.mp4 (no sound) and image.png."""
    folder = tmp_path_factory.mktemp("media")
    picture = ["-f", "lavfi", "-i", "testsrc=size=320x240:rate=25:duration=10"]
    ffmpeg(*picture, "-f", "lavfi", "-i", "sine=duration=10",
           "-af", "volume='lt(t,2)+between(t,4,6)+gt(t,8)':eval=frame",
           "-pix_fmt", "yuv420p", "-c:a", "aac", folder / "pauses.mp4")
    ffmpeg(*picture, "-pix_fmt", "yuv420p", folder / "mute.mp4")
    ffmpeg("-f", "lavfi", "-i", "testsrc=size=320x240", "-frames:v", "1", folder / "image.png")
    return folder


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, args)], check=True)


def info(content, tmp_path):
    """Format, size and length of each stream of a downloaded result."""
    path = tmp_path / f"{uuid.uuid4().hex}.bin"
    path.write_bytes(content)
    out = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", str(path)],
                         check=True, capture_output=True).stdout
    return {s["codec_type"]: s for s in json.loads(out)["streams"]}
