"""Cuts images to another format around the people in them. Videos do it in Tools/video/reframe.py."""
import datetime
import json

import numpy as np
import pytz
from PIL import Image, ImageOps

import utils.env as env
from utils.img_handler import Img_Handler
from utils.tool_msg import ToolMSG
from vision.detect import FACES, detect
from vision.reframe import InvalidReframe, aim, corners, crop_size, side, validate_params

CODES = {"wrong_procedure": 2300, "error_processing": 2301, "invalid_parameters": 2302}


def reframe(image, params):
    """The image in the chosen format, and how many faces were found.

    Without faces it is cut around its centre.
    """
    options = validate_params(params)
    # Photos of a phone on its side say so in their metadata
    image = ImageOps.exif_transpose(image)
    crop = crop_size(*image.size, options)
    if crop is None:
        return image, 0
    boxes = [found.box for found in detect(np.array(image.convert("RGB")), [FACES])]
    boxes.sort(key=side, reverse=True)
    centre = aim(boxes, image.size, crop) if boxes else (image.width / 2, image.height / 2)
    return image.crop(corners(centre, image.size, crop)), len(boxes)


class Reframe:
    def __init__(self):
        self._images = Img_Handler()
        self._tool_msg = ToolMSG("picturas-reframe-tool-ms", "reframe", env.RABBITMQ_HOST,
                                 env.RABBITMQ_PORT, env.RABBITMQ_USERNAME, env.RABBITMQ_PASSWORD)
        self._counter = 0

    def callback(self, ch, method, properties, body):
        info = json.loads(body)
        msg_id, params = info["messageId"], info["parameters"]
        source, output = params["inputImageURI"], params["outputImageURI"]
        started = datetime.datetime.now(pytz.utc)
        reply_id = f"reframe-{self._counter}-{msg_id}"
        self._counter += 1

        error = None
        try:
            if info["procedure"] != "reframe":
                error = "wrong_procedure", "The procedure received does not fit into this tool"
            else:
                result, found = reframe(self._images.get_img(source), params)
                self._images.store_img(result, output)
                print(f"[reframe] msg={msg_id} faces={found} size={result.size}", flush=True)
        except InvalidReframe as e:
            error = "invalid_parameters", str(e)
        except Exception as e:  # noqa: BLE001 - reported to the user
            print(f"[reframe] msg={msg_id} failed: {e}", flush=True)
            error = "error_processing", "The image could not be reframed"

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
        print("[reframe] waiting for images", flush=True)
        while True:
            self._tool_msg.read_msg(self.callback)


if __name__ == "__main__":
    Reframe().run()
