"""Hides faces and licence plates in images. Videos do it in Tools/video/anonymize.py."""
import datetime
import json

import numpy as np
import pytz
from PIL import Image, ImageOps

import utils.env as env
from utils.img_handler import Img_Handler
from utils.tool_msg import ToolMSG
from vision.detect import detect
from vision.hide import InvalidAnonymization, hide, kinds, validate_params

CODES = {"wrong_procedure": 2200, "error_processing": 2201, "invalid_parameters": 2202}


def anonymize(image, params):
    """The image without its faces or plates, and how many were found."""
    options = validate_params(params)
    # Photos of a phone on its side say so in their metadata; faces are found upright
    image = ImageOps.exif_transpose(image)
    alpha = image.convert("RGBA").getchannel("A") if image.has_transparency_data else None
    pixels = np.array(image.convert("RGB"))
    found = detect(pixels, kinds(options))
    hide(pixels, [detection.box for detection in found], options)
    result = Image.fromarray(pixels)
    if alpha is not None:
        result.putalpha(alpha)
    return result, len(found)


class Anonymize:
    def __init__(self):
        self._images = Img_Handler()
        self._tool_msg = ToolMSG("picturas-anonymize-tool-ms", "anonymize", env.RABBITMQ_HOST,
                                 env.RABBITMQ_PORT, env.RABBITMQ_USERNAME, env.RABBITMQ_PASSWORD)
        self._counter = 0

    def callback(self, ch, method, properties, body):
        info = json.loads(body)
        msg_id, params = info["messageId"], info["parameters"]
        source, output = params["inputImageURI"], params["outputImageURI"]
        started = datetime.datetime.now(pytz.utc)
        reply_id = f"anonymize-{self._counter}-{msg_id}"
        self._counter += 1

        error = None
        try:
            if info["procedure"] != "anonymize":
                error = "wrong_procedure", "The procedure received does not fit into this tool"
            else:
                result, found = anonymize(self._images.get_img(source), params)
                self._images.store_img(result, output)
                print(f"[anonymize] msg={msg_id} found={found}", flush=True)
        except InvalidAnonymization as e:
            error = "invalid_parameters", str(e)
        except Exception as e:  # noqa: BLE001 - reported to the user
            print(f"[anonymize] msg={msg_id} failed: {e}", flush=True)
            error = "error_processing", "The image could not be anonymized"

        now = datetime.datetime.now(pytz.utc)
        elapsed = (now - started).total_seconds() * 1000
        if error:
            # ToolMSG swaps the two ids in errors: swapped here too, so that the
            # orchestrator recognises the job
            self._tool_msg.send_msg(reply_id, msg_id, now.isoformat(), "error", elapsed, None,
                                    err_code=CODES[error[0]], err_msg=error[1], og_img_uri=source)
        else:
            self._tool_msg.send_msg(msg_id, reply_id, now.isoformat(), "success", elapsed, output)

    def run(self):
        print("[anonymize] waiting for images", flush=True)
        while True:
            self._tool_msg.read_msg(self.callback)


if __name__ == "__main__":
    Anonymize().run()
