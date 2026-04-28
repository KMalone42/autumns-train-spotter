from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Deque, Optional, Tuple, cast

import cv2


@dataclass(frozen=True)
class ClipConfig:
    pre_seconds: float = 5.0
    post_seconds: float = 5.0
    output_dir: Path = Path("clips")
    codec: str = "mp4v"


@dataclass(frozen=True)
class Detection:
    xyxy: Tuple[int, int, int, int]
    confidence: float
    class_id: int


class TrainDetector:
    """Minimal abstraction for train detection."""

    def detect(self, frame) -> list[Detection]:  # pragma: no cover
        return []

    def is_train_present(self, frame) -> bool:
        return bool(self.detect(frame))


class YoloCocoDetector(TrainDetector):
    """YOLOv8 COCO object detector.

    Useful class ids:
    - person: 0
    - train: 6

    The weights path may be either:
    - a local `.pt` checkpoint file, or
    - a model name like `yolov8n.pt` that Ultralytics can resolve/download.
    """

    def __init__(self, weights_path: Path = Path("yolov8n.pt")):
        self._weights_path = weights_path
        self._model: Any | None = None

    def _load(self) -> None:
        if self._model is not None:
            return
        try:
            from ultralytics import YOLO  # type: ignore
        except Exception as exc:  # pragma: no cover
            raise RuntimeError(
                "ultralytics is not installed; install it to enable YOLO detection"
            ) from exc

        weights_str = str(self._weights_path)
        try:
            self._model = YOLO(weights_str)
        except Exception:
            # Common failure mode: a repo accidentally includes a small text file
            # named like a checkpoint (e.g. a Python snippet), which PyTorch
            # cannot unpickle as weights.
            if self._weights_path.exists() and self._weights_path.stat().st_size < 1024 * 1024:
                try:
                    self._model = YOLO("yolov8n.pt")
                    return
                except Exception:
                    pass
            raise

    def detect(self, frame) -> list[Detection]:  # pragma: no cover
        self._load()
        model = cast(Any, self._model)
        results = model(frame, verbose=False)
        if not results:
            return []

        r0 = results[0]
        if r0.boxes is None:
            return []

        detections: list[Detection] = []
        for box in r0.boxes:
            cls_id = int(box.cls[0])

            xyxy_raw = box.xyxy[0].tolist()
            if len(xyxy_raw) != 4:
                continue
            xyxy = (
                int(xyxy_raw[0]),
                int(xyxy_raw[1]),
                int(xyxy_raw[2]),
                int(xyxy_raw[3]),
            )

            conf = float(box.conf[0])
            detections.append(Detection(xyxy=xyxy, confidence=conf, class_id=cls_id))

        return detections


class TrainClipper:
    """Buffers frames and writes a clip when detection triggers."""

    def __init__(
        self,
        config: ClipConfig = ClipConfig(),
        detector: Optional[TrainDetector] = None,
    ):
        self.config = config
        self.detector = detector or TrainDetector()

        self._buffer: Deque[Any] = deque()
        self._buffer_maxlen: int = 0

        self._recording = False
        self._post_deadline: Optional[float] = None

        self._writer: Any | None = None
        self._fps: float = 20.0
        self._frame_size: Optional[Tuple[int, int]] = None

        self.config.output_dir.mkdir(exist_ok=True)

    def configure_stream(self, fps: float, frame_size: Tuple[int, int]) -> None:
        self._fps = fps or 20.0
        self._frame_size = frame_size
        self._buffer_maxlen = max(1, int(self._fps * self.config.pre_seconds))
        self._buffer = deque(maxlen=self._buffer_maxlen)

    def _start_clip(self) -> None:
        if self._frame_size is None:
            raise RuntimeError("TrainClipper stream not configured")

        now = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = self.config.output_dir / f"trainclip-{now}.mp4"

        fourcc = cv2.VideoWriter_fourcc(*self.config.codec)  # type: ignore[attr-defined]
        writer = cv2.VideoWriter(str(out_path), fourcc, self._fps, self._frame_size)
        if not writer.isOpened():
            writer.release()
            raise RuntimeError(f"Could not open VideoWriter for {out_path}")

        self._writer = writer
        self._recording = True

        for buffered_frame in list(self._buffer):
            self._writer.write(buffered_frame)

    def _stop_clip(self) -> None:
        if self._writer is not None:
            self._writer.release()
        self._writer = None
        self._recording = False
        self._post_deadline = None

    def process_frame(self, frame, now_seconds: float, train_present: Optional[bool] = None) -> None:
        if self._frame_size is None:
            h, w = frame.shape[:2]
            self.configure_stream(self._fps, (w, h))

        self._buffer.append(frame)

        if train_present is None:
            train_present = self.detector.is_train_present(frame)

        if train_present and not self._recording:
            self._start_clip()
            self._post_deadline = now_seconds + self.config.post_seconds

        if self._recording and self._writer is not None:
            self._writer.write(frame)

            if train_present:
                self._post_deadline = now_seconds + self.config.post_seconds

            if self._post_deadline is not None and now_seconds >= self._post_deadline:
                self._stop_clip()
