"""Follows detections through a video, so that nothing blinks or shows up late.

Only some frames are analysed. Detections of the same thing are joined in a track;
between them its position is interpolated, and it is held for a moment before the
first and after the last one, when it was there but not recognised yet.
"""
from vision.detect import FACES, PLATES

PER_SECOND = 10    # analysed frames
MAX_GAP = 1.0      # s without being recognised and still the same track
HOLD = 0.5         # s hidden before the first and after the last detection
# Weak detections continue a track, but it needs a sure one or several weak ones
MIN_SCORE = {FACES: 0.5, PLATES: 0.25}
SURE_SCORE = {FACES: 0.7, PLATES: 0.5}
SEVERAL = 3


def _side(box):
    return max(box[2] - box[0], box[3] - box[1])


def _distance(track, frame, box):
    """Between the box and where the track should be by now; None if it is something else."""
    last_frame, last = track[-1]
    sizes = _side(box) / max(1e-6, _side(last))
    if not 0.5 <= sizes <= 2:
        return None
    shift = [0.0, 0.0]
    if len(track) > 1 and frame > last_frame:
        before_frame, before = track[-2]
        ahead = (frame - last_frame) / (last_frame - before_frame)
        shift = [(last[i] + last[i + 2] - before[i] - before[i + 2]) / 2 * ahead for i in (0, 1)]
    centre = [(last[i] + last[i + 2]) / 2 + shift[i] for i in (0, 1)]
    away = sum(((box[i] + box[i + 2]) / 2 - centre[i]) ** 2 for i in (0, 1)) ** 0.5
    return away if away <= max(_side(box), _side(last)) else None


def follow(samples, fps):
    """Tracks [(kind, [(frame, box), ...])] from [(frame, detections), ...] in order."""
    tracks = []  # kind, boxes, best score
    for frame, detections in samples:
        active = [t for t in tracks if frame - t[1][-1][0] <= MAX_GAP * fps]
        pairs = []
        for i, found in enumerate(detections):
            for j, (kind, boxes, _) in enumerate(active):
                away = _distance(boxes, frame, found.box) if kind == found.kind else None
                if away is not None:
                    pairs.append((away, i, j))
        used_detections, used_tracks = set(), set()
        for _, i, j in sorted(pairs):
            if i not in used_detections and j not in used_tracks:
                used_detections.add(i)
                used_tracks.add(j)
                active[j][1].append((frame, detections[i].box))
                active[j][2] = max(active[j][2], detections[i].score)
        for i, found in enumerate(detections):
            if i not in used_detections:
                tracks.append([found.kind, [(frame, found.box)], found.score])
    return [(kind, boxes) for kind, boxes, best in tracks
            if best >= SURE_SCORE[kind] or len(boxes) >= SEVERAL]


def boxes_per_frame(tracks, fps):
    """{frame: [box, ...]} with the gaps filled."""
    frames = {}
    hold = round(HOLD * fps)
    for _, boxes in tracks:
        first, last = boxes[0], boxes[-1]
        for frame in range(max(0, first[0] - hold), first[0]):
            frames.setdefault(frame, []).append(first[1])
        for (start, a), (end, b) in zip(boxes, boxes[1:]):
            for frame in range(start, end):
                part = (frame - start) / (end - start)
                frames.setdefault(frame, []).append(tuple(p + (q - p) * part for p, q in zip(a, b)))
        for frame in range(last[0], last[0] + hold + 1):
            frames.setdefault(frame, []).append(last[1])
    return frames
