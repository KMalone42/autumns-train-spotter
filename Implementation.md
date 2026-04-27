# Implementation Status

This document tracks planned features from `README.md` and how far the repo currently implements them.

## Planned Features Checklist

- [~] **Train clipping (YOLO-triggered pre/post roll)**
  - Planned: detect trains (YOLO) and save clips from ~5s before appearance to ~5s after disappearance.
  - Status: core buffering/write logic scaffolded, not wired into Flask capture loop.
  - Evidence: `train_clipper.py` implements `TrainClipper` with pre/post buffering and `.mp4` writing.
  - Notes: YOLO integration is optional and currently a placeholder (`YoloTrainDetector` requires `ultralytics`).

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

- [ ] **YOLO box viewer toggle**
  - Planned: ability to include/exclude YOLO boxes in saved clips.
  - Status: not implemented.

- [~] **Parallax scrolling / visual design**
  - Planned: parallax scrolling for a “beautiful” site.
  - Status: basic parallax-style hero is wired into templates.
  - Evidence: `static/css/styles.css` and `templates/base.html`.
  - Notes: background image + richer layout still pending.

## Notes

- `app.py` was reworked to use Jinja templates and a working `/video_feed` MJPEG route.
- Next steps for implementation:
  - Add actual clip creation (recording + file writing).
  - Integrate YOLO train detection into the capture loop.
  - Add the YOLO box overlay toggle.
