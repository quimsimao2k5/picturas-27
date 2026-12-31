# Phase 3 progress

Handover for the next session. Last updated: 2026-12-31. Delivery: **2027-01-08**; defences:
2027-01-11 to 15. Individual work. How the code works is in `AGENTS.md`; this file only says what is
done, what is missing and what was measured. Remove it before the delivery if it is not wanted there.

## Rules agreed with the author

- Work on `fase-3`, which starts at the official commit `0523102` (the starting commit to state in
  the report). `main` and `fase-2` hold the group's Phase 2: do not touch them.
- Small commits, without co-author or "generated with" lines.
- Kubernetes and serverless GPU were discarded: only future work in the report.
- The app runs on a cloud VM (`cloud/picturas-vm.sh`), not on the local machine. Stop it after each
  use (`down`); do not destroy it before the defences. It was left stopped.
- The two guideline PDFs in the root are not committed.

## Features

| Feature | Origin | State |
|---|---|---|
| Remove silences | PL2-G6/UC-VID-001 | Done, tested, tried by the author on a real video |
| Hide faces and licence plates (images and videos) | PL2-G5/UC-VID-004, PL2-G6/UC-VID-003 | Done, tested, tried by the author on a real video |
| Reframe following the subject (images and videos) | PL3-G1/UC-VID-005 | **Not started** |

Also done: three video queues, cancelling that really stops the job, refund of undelivered
operations, time and memory limits, 3 attempts and dead-letter queue, health checks, premium priority,
reconnection after a RabbitMQ restart, portrait phone videos, trim ending at the rounded duration.

## Next steps

1. **Deploy**: commit `7c87d77` (trim rounding) passed the local tests but is not on the VM yet. The
   next `cloud/picturas-vm.sh up` sends it.
2. **Reframe** (`reframe`). Only the routing exists: `videoLane` in `projects/utils/video.js` already
   sends that name to `video_vision`. Proposal, not yet confirmed by the author:
   - Formats 9:16, 1:1, 4:5 and 16:9; smooth camera movement; centre crop plus a `notice` when there
     is no face.
   - Reuse `Tools/vision/detect.py` and `track.py`, and the first-pass pattern of
     `Tools/video/anonymize.py`. Unlike anonymizing, it changes the frame size, so its position among
     the other effects matters.
   - PL3-G1's report leaves open: smart reframe (deferred to Phase 3), blurred background, choosing
     the crop position.
   - Same places as `anonymize`: worker and tests, image service + queue + Compose, rules in
     `projects/utils/video.js`, `advanced_tools` in `projects/routes/projects.js`, toolbar panel, e2e
     test, `README.md`, `AGENTS.md`, and credit for PL3-G1 in `AUTHORS.md`.
   - Plan B if it does not work: LUTs (PL3-G7/UC-VID-005).
3. **Check before uploading** (offered, not yet accepted): the server only checks duration and size
   after receiving the whole file, so a 689 s video of almost 500 MB took minutes to be refused
   (premium limit: 600 s). The browser could check both first.
4. **Native ffmpeg filters** instead of PIL for simple effects: only if time is left.
5. **Report and delivery**: see below.

## Known gaps

- Images where nothing is found to hide: no warning and no refund (videos have both).
- An area to hide cannot be drawn by hand; it was only the fallback if plates did not work.
- Detection misses faces turned away, very small ones and distant plates; the interface says so.
- The tunnel does not reconnect by itself if it drops.
- The automatic power-off of the VM (60 min without connections, 12 h at most) was only tested with
  stubs.

## Measurements for the report

On the VM (e2-standard-4), unless stated:

- **Queues**: a quick edit on a 10 s video takes 10.3 s alone and 14.8–16.3 s during a 177 s
  transcription (3 tries), starting after about 1 s. With one queue, Phase 2 measured 141 s.
- **Failures**: worker killed 3 times → error shown, all operations given back; killed once →
  delivered on the second attempt; memory limited to 150 MB → that video fails, the worker survives.
- **Broker restart**: before the fix `project_queue` had no consumers afterwards; now it reconnects.
- **10 s video at 720p** (one run): brightness 10.7 s, hiding faces and plates 29.8 s.
- **Plate models** (local CPU, 20 Wikimedia photos, score ≥ 0.25; no ground truth, results checked by
  eye):

  | YOLOv9 model | Photos with a plate found | Time per photo |
  |---|---|---|
  | t-384 | 7, plus 1 false detection | 41 ms |
  | **t-640 (chosen)** | 8 | 135 ms |
  | s-608 | 9 | 388 ms |

- **Tunnel**: uploads at about 1.9 MB/s before NumPy, 7–13 MB/s after.
- **Tests**: 25 in `projects`, 162 in the video worker, 11 end to end. All passed on their last run,
  but the full worker suite was not repeated after the trim fix (its own file was: 30 passed).

## Report and delivery (not started)

Read the v2 guidelines first. Needed:

- `doc-integracao.pdf`, `src-doc-integracao.zip`, `solucao-integracao.zip` (with `.git`, without
  `node_modules`), run instructions and evidence of the use of AI with how it was validated.
- What was reused, adapted or rewritten from each group, and a traceability matrix. Identifiers:
  `UC-F3-nn`, `REQ-F3-{FUNC}-nnn`, `DA-nn`, `TST-{FUNC}-nn`, origin `PLx-Gy/UC-VID-nnn`.
- Phase 1 submissions of PL2-G5, PL2-G6 and PL3-G1 are in `~/fase1-entregas`, outside this repository.
