"""Face and licence plate detection with small local models (see models/README.md)."""
import os
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

import cv2
import numpy as np

MODELS = Path(__file__).parent / "models"
FACES, PLATES = "faces", "plates"

MAX_SIDE = 1280  # larger pictures are reduced before looking at them
PLATE_INPUT = 640
# Low on purpose: hiding something harmless is better than showing a face
MIN_SCORE = {FACES: 0.6, PLATES: 0.3}


class Detection(NamedTuple):
    kind: str
    box: tuple  # x0, y0, x1, y1 in pixels of the original picture
    score: float


def fit(width, height, side=MAX_SIDE):
    """Size of the picture reduced to `side`, never enlarged."""
    scale = min(1.0, side / max(width, height))
    return max(1, round(width * scale)), max(1, round(height * scale))


@lru_cache(maxsize=1)
def _face_model():
    return cv2.FaceDetectorYN.create(str(MODELS / "face_detection_yunet_2023mar.onnx"), "", (320, 320))


@lru_cache(maxsize=1)
def _plate_model():
    import onnxruntime
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = int(os.getenv("VISION_CPU_THREADS", "2"))
    return onnxruntime.InferenceSession(str(MODELS / "yolo-v9-t-640-license-plates-end2end.onnx"), options,
                                        providers=["CPUExecutionProvider"])


def _faces(rgb, min_score):
    model = _face_model()
    model.setInputSize((rgb.shape[1], rgb.shape[0]))
    model.setScoreThreshold(min_score)
    _, found = model.detect(rgb[:, :, ::-1].copy())
    for face in found if found is not None else []:
        x, y, w, h = map(float, face[:4])
        yield (x, y, x + w, y + h), float(face[-1])


def _plates(rgb, min_score):
    height, width = rgb.shape[:2]
    scale = PLATE_INPUT / max(width, height)
    w, h = max(1, round(width * scale)), max(1, round(height * scale))
    left, top = (PLATE_INPUT - w) // 2, (PLATE_INPUT - h) // 2
    canvas = np.full((PLATE_INPUT, PLATE_INPUT, 3), 114, np.uint8)
    canvas[top:top + h, left:left + w] = cv2.resize(rgb, (w, h), interpolation=cv2.INTER_LINEAR)
    batch = canvas.transpose(2, 0, 1)[None].astype(np.float32) / 255
    model = _plate_model()
    # each row: batch, x0, y0, x1, y1, class, score
    for row in model.run(None, {model.get_inputs()[0].name: batch})[0]:
        if row[6] >= min_score:
            box = ((row[1] - left) / scale, (row[2] - top) / scale, (row[3] - left) / scale, (row[4] - top) / scale)
            yield tuple(map(float, box)), float(row[6])


def detect(rgb, kinds, min_score=MIN_SCORE, size=None):
    """Detections in an RGB picture. `size` is the original one if `rgb` was already reduced."""
    width, height = size or (rgb.shape[1], rgb.shape[0])
    target = fit(rgb.shape[1], rgb.shape[0])
    if target != (rgb.shape[1], rgb.shape[0]):
        rgb = cv2.resize(rgb, target, interpolation=cv2.INTER_AREA)
    sx, sy = width / rgb.shape[1], height / rgb.shape[0]
    return [Detection(kind, (x0 * sx, y0 * sy, x1 * sx, y1 * sy), score)
            for kind, find in ((FACES, _faces), (PLATES, _plates)) if kind in kinds
            for (x0, y0, x1, y1), score in find(rgb, min_score[kind])]
