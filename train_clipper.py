from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Deque, Optional

import cv2


@dataclass(frozen=True)
class ClipConfig:
    pre_seconds: float = 5.0
    post_seconds: float = 5.0
    output_dir: Path = Path("clips")
    codec: str = "mp4v"


class TrainDetector:
    """A small abstraction for train detection.

    This is intentionally lightweight so we can plug in YOLO later.
    """

    def is_train_present(self, frame) -> bool:  # pragma: no cover
        return False


class YoloTrainDetector(TrainDetector):
    def __init__(self, weights_path: Path = Path("yolo-Weights/yolov8n.pt")):
        self._weights_path = weights_path
        self._model = None

    def _load(self):
        if self._model is not None:
            return
        try:
            from ultralytics import YOLO  # type: ignore
        except Exception as exc:  # pragma: no cover
            raise RuntimeError(
                "ultralytics is not installed; install it to enable YOLO detection"
            ) from exc

        self._model = YOLO(str(self._weights_path))

    def is_train_present(self, frame) -> bool:  # pragma: no cover
        self._load()
        results = self._model(frame, verbose=False)
        # NOTE: model class IDs depend on weights; this is a placeholder.
        # A future change should filter by the COCO class id for 'train'.
        return len(results) > 0


class TrainClipper:
    """Buffers frames and writes a clip when detection triggers.

    Not wired into the Flask app yet; this is the core logic scaffold.
    """

    def __init__(
        self,
        config: ClipConfig = ClipConfig(),
        detector: Optional[TrainDetector] = None,
    ):
        self.config = config
        self.detector = detector or TrainDetector()
        self._buffer: Deque = deque()
        self._buffer_maxlen: int = 0
        self._recording = False
        self._post_deadline: Optional[float] = None
        self._writer = None
        self._fps = 20.0
        self._frame_size = None

        self.config.output_dir.mkdir(exist_ok=True)

    def configure_stream(self, fps: float, frame_size):
        self._fps = fps or 20.0
        self._frame_size = frame_size
        self._buffer_maxlen = max(1, int(self._fps * self.config.pre_seconds))
        self._buffer = deque(maxlen=self._buffer_maxlen)

    def _start_clip(self):
        now = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = self.config.output_dir / f"trainclip-{now}.mp4"

        fourcc = cv2.VideoWriter_fourcc(*self.config.codec)
        self._writer = cv2.VideoWriter(str(out_path), fourcc, self._fps, self._frame_size)
        self._recording = True

        for buffered_frame in list(self._buffer):
            self._writer.write(buffered_frame)

    def _stop_clip(self):
        if self._writer is not None:
            self._writer.release()
        self._writer = None
        self._recording = False
        self._post_deadline = None

    def process_frame(self, frame, now_seconds: float):
        if self._frame_size is None:
            h, w = frame.shape[:2]
            self.configure_stream(self._fps, (w, h))

        self._buffer.append(frame)

        train_present = self.detector.is_train_present(frame)

        if train_present and not self._recording:
            self._start_clip()
            self._post_deadline = now_seconds + self.config.post_seconds

        if self._recording:
            self._writer.write(frame)

            if train_present:
                self._post_deadline = now_seconds + self.config.post_seconds

            if self._post_deadline is not None and now_seconds >= self._post_deadline:
                self._stop_clip()
