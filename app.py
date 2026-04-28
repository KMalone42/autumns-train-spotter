from __future__ import annotations

from pathlib import Path
from shutil import disk_usage

import os
import threading
import time
from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np
from flask import Flask, Response, abort, redirect, render_template, request, send_from_directory, url_for

from train_clipper import ClipConfig, Detection, TrainClipper, YoloCocoDetector

app = Flask(__name__)

CLIPS_DIR = Path("clips")
CLIPS_DIR.mkdir(exist_ok=True)


def _open_capture() -> cv2.VideoCapture:
    source = os.getenv("CAM_SOURCE", "0")
    try:
        cap: cv2.VideoCapture = cv2.VideoCapture(int(source))
    except ValueError:
        cap = cv2.VideoCapture(source)

    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera source: {source}")
    return cap


def _error_frame(message: str):
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.putText(
        img,
        "Camera error",
        (20, 60),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.2,
        (0, 0, 255),
        3,
        cv2.LINE_AA,
    )
    y = 110
    for line in message.splitlines():
        cv2.putText(
            img,
            line[:90],
            (20, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )
        y += 30
    return img


COCO_LABELS = {
    0: "person",
    6: "train",
}


def _draw_detections(frame, detections: list[Detection]) -> None:
    for det in detections:
        x1, y1, x2, y2 = det.xyxy
        label = COCO_LABELS.get(det.class_id, str(det.class_id))
        color = (0, 255, 0) if det.class_id == 6 else (255, 128, 0)
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(
            frame,
            f"{label} {det.confidence:.2f}",
            (x1, max(0, y1 - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            color,
            1,
            cv2.LINE_AA,
        )


@dataclass
class _PipelineFrame:
    frame_id: int
    jpeg_plain: bytes
    jpeg_boxes: bytes


class VideoPipeline:
    def __init__(self):
        self._lock = threading.Lock()
        self._cond = threading.Condition(self._lock)
        self._thread: Optional[threading.Thread] = None
        self._running = False

        self._latest: Optional[_PipelineFrame] = None
        self._frame_id = 0

    def ensure_started(self) -> None:
        with self._lock:
            if self._running:
                return
            self._running = True
            self._thread = threading.Thread(target=self._run, name="video-pipeline", daemon=True)
            self._thread.start()

    def get_latest(self, last_frame_id: int) -> _PipelineFrame:
        self.ensure_started()
        with self._cond:
            self._cond.wait_for(lambda: self._latest is not None and self._latest.frame_id != last_frame_id)
            return self._latest  # type: ignore[return-value]

    def _publish(self, jpeg_plain: bytes, jpeg_boxes: bytes) -> None:
        with self._cond:
            self._frame_id += 1
            self._latest = _PipelineFrame(
                frame_id=self._frame_id,
                jpeg_plain=jpeg_plain,
                jpeg_boxes=jpeg_boxes,
            )
            self._cond.notify_all()

    def _run(self) -> None:
        try:
            cap = _open_capture()
        except Exception as exc:
            while True:
                img = _error_frame(str(exc))
                ok, buffer = cv2.imencode(".jpg", img)
                jpeg = buffer.tobytes() if ok else b""
                self._publish(jpeg_plain=jpeg, jpeg_boxes=jpeg)
                time.sleep(1.0)

        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0)
        if fps <= 0:
            fps = 20.0

        weights = os.getenv("YOLO_WEIGHTS", "yolov8n.pt")
        detector = YoloCocoDetector(weights_path=Path(weights))
        yolo_ok = True

        clipper = TrainClipper(config=ClipConfig(output_dir=CLIPS_DIR), detector=detector)
        configured = False

        try:
            while True:
                ret, img = cap.read()
                if not ret:
                    err_img = _error_frame("Camera read failed")
                    ok, buffer = cv2.imencode(".jpg", err_img)
                    jpeg = buffer.tobytes() if ok else b""
                    self._publish(jpeg_plain=jpeg, jpeg_boxes=jpeg)
                    time.sleep(0.25)
                    continue

                if not configured:
                    h, w = img.shape[:2]
                    clipper.configure_stream(fps, (w, h))
                    configured = True

                detections: list[Detection] = []
                if yolo_ok:
                    try:
                        detections = detector.detect(img)
                    except Exception as exc:
                        app.logger.exception("YOLO detection failed; disabling: %s", exc)
                        yolo_ok = False
                        detections = []

                train_present = any(d.class_id == 6 for d in detections)
                clipper.process_frame(img, time.monotonic(), train_present=train_present)

                # Encode a plain stream once per frame.
                ok_plain, buffer_plain = cv2.imencode(".jpg", img)
                jpeg_plain = buffer_plain.tobytes() if ok_plain else b""

                # Encode a boxed stream once per frame.
                boxed = img.copy()
                _draw_detections(boxed, detections)
                ok_boxes, buffer_boxes = cv2.imencode(".jpg", boxed)
                jpeg_boxes = buffer_boxes.tobytes() if ok_boxes else jpeg_plain

                self._publish(jpeg_plain=jpeg_plain, jpeg_boxes=jpeg_boxes)
        finally:
            cap.release()


_pipeline = VideoPipeline()


def generate_frames(*, show_boxes: bool):
    last_frame_id = -1
    while True:
        latest = _pipeline.get_latest(last_frame_id)
        last_frame_id = latest.frame_id

        jpeg = latest.jpeg_boxes if show_boxes else latest.jpeg_plain
        if not jpeg:
            time.sleep(0.05)
            continue

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"
        )


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/video_feed")
def video_feed():
    show_boxes = request.args.get("boxes", "0") == "1"
    return Response(
        generate_frames(show_boxes=show_boxes),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )


@app.route("/clips")
def clips():
    clips_list = sorted(
        (p for p in CLIPS_DIR.glob("*.mp4")),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )

    usage = disk_usage(CLIPS_DIR)
    free_gb = usage.free / (1024**3)
    total_gb = usage.total / (1024**3)
    used_pct = (usage.used / usage.total) * 100 if usage.total else 0

    low_storage = free_gb < 2.0

    return render_template(
        "clips.html",
        clips=clips_list,
        free_gb=free_gb,
        total_gb=total_gb,
        used_pct=used_pct,
        low_storage=low_storage,
    )


@app.post("/clips/<path:filename>/delete")
def delete_clip(filename: str):
    target = (CLIPS_DIR / filename).resolve()
    if target.parent != CLIPS_DIR.resolve():
        abort(400)
    if target.exists():
        target.unlink()
    return redirect(url_for("clips"))


@app.route("/clips/<path:filename>")
def get_clip(filename: str):
    target = (CLIPS_DIR / filename).resolve()
    if target.parent != CLIPS_DIR.resolve():
        abort(400)
    if not target.exists():
        abort(404)
    return send_from_directory(CLIPS_DIR, filename, as_attachment=False)


if __name__ == "__main__":
    app.run(debug=True)
