# PictuRAS Authors

PictuRAS is a cumulative effort of several generations of students of _Requisitos e Arquitetura
de Software_ at the **University of Minho**. Please keep this file growing rather than
replacing it: add a new section for each new generation or contribution.

## Original authors — Group A, 2024/2025

The initial design and implementation:

- **PG55926** — Carlos Alberto Ribeiro
- **PG55932** — Diogo Cardoso Ferreira
- **PG55934** — Diogo Gomes Matos
- **PG55946** — Guilherme João Fernandes Barbosa
- **PG57558** — João Henrique Costa Ferreira
- **PG55958** — João Manuel Matos Fernandes
- **PG55969** — José Filipe Ribeiro Rodrigues
- **PG55973** — Juciano Gomes Farias Junior
- **PG55989** — Nuno Ricardo Silva Gomes

## Evolution — Group PL3-G, 2025/2026

Contributed HTTPS/TLS termination, encryption at rest and field-level encryption, automated
database backups, the generative expand tool with its local mock, third-party watermark tool
integration, and assorted frontend and service improvements:

- **PG60259** — Gabriel Veloso Antunes
- **PG60263** — Guilherme Pinto Pinho
- **PG60284** — Miguel Freixo Machado
- **PG61515** — Diogo Miguel Pinto
- **PG61534** — Mariana Miguel Pinto

## Video support — Group PL1-G4, 2026/2027

Contributed video support as an MVP: video upload with validation and per-plan limits, the
`video_tool` ffmpeg worker, the video-only `trim` and `speed` tools, and the frontend for video
upload, playback and editing:

- **PG61468** — José Nuno Fernandes do Vale Taveira Campelo
- **PG62409** — Martim Pereira Ribeiro
- **PG63966** — Gonçalo José Vieira de Castro
- **PG64019** — Pedro Miguel Cardoso Ribeiro

## Phase 1 ideas — Groups PL2-G5 and PL5-G6, 2026/2027

Automatic subtitles and frame extraction were adapted by the lecturers from these groups'
Phase 1 submissions (see [Video Tools](README.md#-video-tools)); they are not wholesale imports.

**PL2-G5** — automatic subtitles with local Faster-Whisper, speech/no-audio handling, and
interval-based frame sampling with bounded output:

- **PG63933** — Cláudio Rafael Oliveira Ferreira
- **PG63948** — Diogo Linhares Campos
- **PG64003** — Marco António Ferreira Abreu
- **PG64010** — Nelson Daniel Araújo Sousa

**PL5-G6** — count-based PNG/JPEG frame extraction, frame manifests with timestamps and atomic
output:

- **PG64011** — Nuno Daniel Abreu da Silva
- **PG64042** — Vicente Alexandre Fernandes da Silva
- **PG64044** — Vítor Hugo Inácio Mina
- **PG65418** — João Pedro Belece Bernardo

## Phase 3 — individual work, 2026/2027

- **PG63986** — Joaquim Cunha

_Note: minor improvements and adjustments have also been introduced by the course lecturers._

## Phase 3 integration — 2026/2027

Features of other groups' Phase 1 submissions adapted to this repository (see
[Video Tools](README.md#-video-tools)); they are not wholesale imports.

**PL2-G5** — hiding faces (UC-VID-004): YuNet face detector and blur/pixelate styles. The team is
listed above, under subtitles.

**PL2-G6** — removal of silences from spoken videos (UC-VID-001): detection rules, option ranges
and profiles; hiding licence plates, tracking and the "nothing found" rule (UC-VID-003):

- **PG63923** — António Sousa
- **PG63926** — Bruno Vale
- **PG63927** — Bruno Sousa
- **PG63947** — Diogo Macedo
- **PG65442** — Sérgio Vieira

**PL3-G1** — changing the format of a video (UC-VID-005): the formats and the centred cut. Following
the subject, which the group left for Phase 3, is new:

- **PG65413** — Gonçalo Rocha Sousa Freitas
- **PG63962** — George Gabriel Corbu
- **PG64024** — Rodrigo Alexandre Bastião Cancelinha
- **PG64013** — Oliver Favero Teixeira
