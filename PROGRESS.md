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
| Reframe following the subject (images and videos) | PL3-G1/UC-VID-005 | Done, tested; not yet tried on a real video |

Also done: three video queues, cancelling that really stops the job, refund of undelivered
operations, time and memory limits, 3 attempts and dead-letter queue, health checks, premium priority,
reconnection after a RabbitMQ restart, portrait phone videos, trim ending at the rounded duration.

## Next steps

1. **Reframe, to be tried by the author** on a real video with people: so far only with a portrait
   moved over synthetic backgrounds.
2. **Report and delivery**: first full version written, see below for what is left. The most urgent.
3. **Check before uploading** (offered, not yet accepted): the server only checks duration and size
   after receiving the whole file, so a 689 s video of almost 500 MB took minutes to be refused
   (premium limit: 600 s). The browser could check both first.
4. **Native ffmpeg filters** instead of PIL for simple effects: only if time is left.

## Known gaps

- Images where nothing is found to hide: no warning and no refund (videos have both).
- Reframe: follows faces only, does not know who is speaking, no position by hand, and images say
  nothing when no face is found. PL3-G1's black bars and blurred background were left out. Fades
  between shots are not recognised as cuts. Subtitles placed before it are cut (the panel warns).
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
- **10 s video at 720p** (one run): brightness 10.7 s, hiding faces and plates 29.8 s. Another run,
  with a face crossing it: brightness 10.7 s, reframing to 9:16 17.1 s, hiding 31.8 s.
- **Reframe camera** (local, face moving 250 px/s in 720p, stopping twice): 0 px of movement while the
  face only shakes, 11.3 px per frame at most, and never a change of more than 0.4 px between frames.
- **Plate models** (local CPU, 20 Wikimedia photos, score ≥ 0.25; no ground truth, results checked by
  eye):

  | YOLOv9 model | Photos with a plate found | Time per photo |
  |---|---|---|
  | t-384 | 7, plus 1 false detection | 41 ms |
  | **t-640 (chosen)** | 8 | 135 ms |
  | s-608 | 9 | 388 ms |

- **Tunnel**: uploads at about 1.9 MB/s before NumPy, 7–13 MB/s after.
- **Tests** (2026-12-31, all passed): 28 in `projects`, 212 in the video worker, 15 end to end on the VM.

## Report and delivery

The report is in `Documentacao/relatorio-fase3/` (Typst, one file per chapter, build steps in its README).
What only the author can complete is marked with `#falta[...]` and `#preencher[...]`: the PL3-G7 report
(second origin of reframing, never read), the reframe trial, the critical analysis, the lessons learned
and the delivered commit. Do not fill those in without the author's words.

Needed for the delivery (v2 guidelines):

- `doc-integracao.pdf`, `src-doc-integracao.zip`, `solucao-integracao.zip` (with `.git`, without
  `node_modules`), run instructions and evidence of the use of AI with how it was validated.
- What was reused, adapted or rewritten from each group, and a traceability matrix. Identifiers:
  `UC-F3-nn`, `REQ-F3-{FUNC}-nnn`, `DA-nn`, `TST-{FUNC}-nn`, origin `PLx-Gy/UC-VID-nnn`.
- Phase 1 submissions of PL2-G5, PL2-G6 and PL3-G1 are in `~/fase1-entregas`, outside this repository.
