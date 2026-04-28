# Implementation Status

This document tracks planned features from `README.md` and how far the repo currently implements them.

## Planned Features Checklist

- [~] **Train clipping (YOLO-triggered pre/post roll)**
  - Planned: detect trains (YOLO) and save clips from ~5s before appearance to ~5s after disappearance.
  - Status: clip buffering/writing is wired into the live capture loop; trigger quality depends on YOLO.
  - Evidence: `train_clipper.py` implements `TrainClipper` and `app.py` feeds frames into it during `/video_feed`.
  - Notes: YOLO should always run for detection; overlay is separately toggleable in the UI.

- [x] **UX: Tabs layout (`Live`, `Saved Clips`)**
  - Planned: a tabbed UI with `Live` and `Saved Clips`.
  - Status: implemented via Jinja templates and nav tabs.
  - Evidence: `templates/base.html`, `templates/index.html`, `templates/clips.html`.

- [~] **Saved clips management**
  - [x] Sort by date
  - [x] Delete saved clips
  - [x] Low storage detection
  - Status: implemented for existing `.mp4` files in `clips/`.
  - Evidence: `app.py` routes `/clips`, `/clips/<file>`, `/clips/<file>/delete`.
  - Notes: clip creation is still pending (no automatic recording yet).

- [~] **YOLO visualization toggle (live view)**
  - Planned: ability to include/exclude YOLO boxes in the UI.
  - Status: implemented for the live MJPEG stream via a checkbox.
  - Evidence: `templates/index.html` adds a "Show YOLO detections" toggle that reloads `/video_feed?boxes=1`.

- [ ] **YOLO box inclusion toggle (saved clips)**
  - Planned: saved clips shouldn’t always include the YOLO boxes.
  - Status: not implemented.
  - Notes: live overlay is toggleable, but clip writing currently uses raw frames.

- [~] **Human detection**
  - Planned: detect humans (COCO `person` class) alongside trains.
  - Status: YOLO runs each frame and can visualize person/train boxes when enabled.
  - Evidence: `train_clipper.py` `YoloCocoDetector` returns COCO detections; `app.py` draws labels for `person` (0) and `train` (6).

- [~] **Parallax scrolling / visual design**
  - Planned: parallax scrolling for a “beautiful” site.
  - Status: basic parallax-style hero is wired into templates.
  - Evidence: `static/css/styles.css` and `templates/base.html`.
  - Notes: background image + richer layout still pending.

- [ ] **Video player (theatre mode / fullscreen)**
  - Planned: stream should start small, with theatre mode or fullscreen options.
  - Status: not implemented (live view is currently a simple MJPEG `<img>`).
  - Evidence: `templates/index.html`.

- [ ] **Docker deploy**
  - Planned: run the project in a Docker container.
  - Status: not implemented.
  - Evidence: no `Dockerfile`/`docker-compose.yml` in repo yet.

- [ ] **Trainer tab (UI stub)**
  - Planned: third tab for training the YOLO model when it gets things wrong.
  - Status: not implemented.
  - Notes: less-ambitious scope first (tab + upload form + placeholder), not a full labeling/training pipeline.

- [ ] **Multi-cam selector**
  - Planned: expandable list under the live feed to switch between multiple cameras.
  - Status: not implemented.
  - Notes: camera source is currently configured via `CAM_SOURCE`, not selectable in the UI.

## Notes

- `app.py` uses Jinja templates and a working `/video_feed` MJPEG route.
- YOLO inference now runs in a shared background pipeline; toggling boxes only affects visualization.
- The camera is opened once per process (no per-request `VideoCapture`).
- Camera source is configurable via `CAM_SOURCE` (defaults to `0`).
- Weights path is configurable via `YOLO_WEIGHTS` (defaults to `yolov8n.pt`).
- Next steps for implementation:
  - Add a "boxes on clips" toggle (whether overlays are burned into saved clips).
  - Add live player UX (theatre mode + fullscreen).
  - Add multi-cam source selector under Live.
  - Add Trainer tab stub (upload + placeholder).
  - Add Docker packaging (`Dockerfile`, optional `docker-compose.yml`).
  - Improve detection/thresholding and performance (frame skipping, batching, etc.).
