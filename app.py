from __future__ import annotations

from pathlib import Path
from shutil import disk_usage

import cv2
from flask import Flask, Response, abort, redirect, render_template, send_from_directory, url_for

app = Flask(__name__)

CLIPS_DIR = Path("clips")
CLIPS_DIR.mkdir(exist_ok=True)


def _open_capture() -> cv2.VideoCapture:
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Could not open camera (index 0)")
    return cap


def generate_frames():
    cap = _open_capture()
    try:
        while True:
            ret, img = cap.read()
            if not ret:
                break

            ok, buffer = cv2.imencode(".jpg", img)
            if not ok:
                continue

            frame = buffer.tobytes()
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
            )
    finally:
        cap.release()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/video_feed")
def video_feed():
    return Response(
        generate_frames(),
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
