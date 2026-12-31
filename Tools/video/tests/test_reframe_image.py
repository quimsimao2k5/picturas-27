"""The image service that reframes, which shares the rules with the video worker."""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from vision.detect import detect

DATA = Path(__file__).parent / "data"
SOURCE = Path(__file__).parents[2] / "reframe" / "reframe.py"
if not SOURCE.exists():
    pytest.skip("not in the video worker's container", allow_module_level=True)
spec = importlib.util.spec_from_file_location("reframe_image", SOURCE)
service = importlib.util.module_from_spec(spec)
spec.loader.exec_module(service)


def photo(x, size=(1200, 600)):
    """A face at one side of a wider transparent picture."""
    image = Image.new("RGBA", size, (128, 128, 128, 0))
    image.paste(Image.open(DATA / "face.jpg").convert("RGBA").resize((160, 200)), (x, 100))
    return image


@pytest.mark.parametrize("x", [0, 700, 1040])
def test_keeps_the_face_and_the_transparency(x):
    result, faces = service.reframe(photo(x), {"format": "9:16"})
    assert faces == 1 and result.size == (336, 600) and result.mode == "RGBA"
    assert result.getchannel("A").getextrema() == (0, 255)
    assert len(detect(np.array(result.convert("RGB")), ["faces"])) == 1


def test_without_faces_it_is_the_centre_and_the_same_format_is_not_cut():
    plain = Image.new("RGB", (800, 400), "red")
    plain.paste("blue", (200, 0, 600, 400))
    result, faces = service.reframe(plain, {"format": "1:1"})
    assert faces == 0 and result.size == (400, 400) and result.getcolors() == [(160000, (0, 0, 255))]
    assert service.reframe(result, {"format": "1:1"})[0].size == (400, 400)


def test_photo_taken_with_the_phone_on_its_side(tmp_path):
    exif = Image.Exif()
    exif[0x0112] = 6  # turn 90 degrees clockwise to show
    photo(700).convert("RGB").rotate(90, expand=True).save(tmp_path / "side.jpg", exif=exif)
    result, faces = service.reframe(Image.open(tmp_path / "side.jpg"), {})
    assert faces == 1 and result.size == (336, 600)


def test_replies(monkeypatch, tmp_path):
    sent = []

    class FakeBroker:
        def __init__(self, *_):
            pass

        def send_rabbit_msg(self, msg, queue):
            sent.append(json.loads(msg))

    monkeypatch.setattr("utils.tool_msg.Rabbit_MQ", FakeBroker)
    worker, out = service.Reframe(), tmp_path / "out.jpg"

    def ask(source, procedure="reframe", **params):
        worker.callback(None, None, None, json.dumps({
            "messageId": "m1", "procedure": procedure, "timestamp": "2026-12-31T00:00:00Z",
            "parameters": {"inputImageURI": str(source), "outputImageURI": str(out), **params}}).encode())
        return sent[-1]["status"], sent[-1]["correlationId"], sent[-1].get("error", {}).get("code")

    assert ask(DATA / "face.jpg", format="1:1") == ("success", "m1", None)
    assert len(set(Image.open(out).size)) == 1
    assert ask(tmp_path / "missing.jpg") == ("error", "m1", 2301)
    assert ask(DATA / "face.jpg", format="4:3") == ("error", "m1", 2302)
    assert ask(DATA / "face.jpg", procedure="border") == ("error", "m1", 2300)
