"""The image service, which shares the detection with the video worker."""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from vision.detect import detect

DATA = Path(__file__).parent / "data"
SOURCE = Path(__file__).parents[2] / "anonymize" / "anonymize.py"
if not SOURCE.exists():
    pytest.skip("not in the video worker's container", allow_module_level=True)
spec = importlib.util.spec_from_file_location("anonymize_image", SOURCE)
service = importlib.util.module_from_spec(spec)
spec.loader.exec_module(service)


def test_hides_and_keeps_transparency():
    image = Image.open(DATA / "face.jpg").convert("RGBA")
    image.putpixel((0, 0), (0, 0, 0, 0))
    result, found = service.anonymize(image, {"plates": False})
    assert found == 1 and result.mode == "RGBA" and result.size == image.size
    assert result.getpixel((0, 0))[3] == 0
    assert detect(np.array(result.convert("RGB")), ["faces"]) == []


def test_photo_taken_with_the_phone_on_its_side(tmp_path):
    exif = Image.Exif()
    exif[0x0112] = 6  # turn 90 degrees clockwise to show
    upright = Image.open(DATA / "face.jpg")
    upright.rotate(90, expand=True).save(tmp_path / "side.jpg", exif=exif)
    result, found = service.anonymize(Image.open(tmp_path / "side.jpg"), {})
    assert found == 1 and result.size == upright.size


@pytest.fixture
def tool(monkeypatch):
    sent = []

    class FakeBroker:
        def __init__(self, *_):
            pass

        def send_rabbit_msg(self, msg, queue):
            sent.append(json.loads(msg))

    monkeypatch.setattr("utils.tool_msg.Rabbit_MQ", FakeBroker)
    return service.Anonymize(), sent


def request(source, output, procedure="anonymize", **params):
    return json.dumps({"messageId": "m1", "procedure": procedure, "timestamp": "2026-12-30T00:00:00Z",
                       "parameters": {"inputImageURI": str(source), "outputImageURI": str(output), **params}}).encode()


def test_replies(tool, tmp_path):
    worker, sent = tool
    out = tmp_path / "out.jpg"
    worker.callback(None, None, None, request(DATA / "plate.jpg", out, style="pixelate"))
    assert sent[-1]["status"] == "success" and sent[-1]["correlationId"] == "m1" and out.exists()
    for bad, code in [(request(tmp_path / "missing.jpg", out), 2201), (request(DATA / "plate.jpg", out, strength="x"), 2202),
                      (request(DATA / "plate.jpg", out, procedure="border"), 2200)]:
        worker.callback(None, None, None, bad)
        assert (sent[-1]["status"], sent[-1]["correlationId"], sent[-1]["error"]["code"]) == ("error", "m1", code)
