from __future__ import annotations

import sys
from typing import Any

import cv2
import numpy as np


class CameraSource:
    """Unified camera interface for USB webcams (OpenCV) and Pi Camera Module 3 (Picamera2)."""

    def __init__(
        self,
        use_picamera: bool = False,
        camera_index: int = 0,
        width: int = 640,
        height: int = 480,
        exposure: float | None = None,
        flip_180: bool = False,
    ) -> None:
        self.use_picamera = bool(use_picamera)
        self.camera_index = int(camera_index)
        self.width = int(width)
        self.height = int(height)
        self.exposure = exposure
        self.flip_180 = bool(flip_180)

        self._cap: cv2.VideoCapture | None = None
        self._picam2: Any = None

        if self.use_picamera:
            self._open_picamera()
        else:
            self._open_usb_camera()

    def _open_picamera(self) -> None:
        try:
            from libcamera import Transform, controls
            from picamera2 import Picamera2
        except ImportError as exc:
            raise RuntimeError(
                "Picamera2 is not available. Install 'python3-picamera2' via apt and create "
                "your virtual environment with '--system-site-packages'."
            ) from exc

        picam2 = Picamera2(camera_num=self.camera_index)
        # In libcamera/Picamera2, 'RGB888' outputs B,G,R byte order matching OpenCV's BGR.
        main_cfg = {"size": (self.width, self.height), "format": "RGB888"}
        transform = Transform(hflip=1, vflip=1) if self.flip_180 else Transform()
        video_cfg = picam2.create_video_configuration(main=main_cfg, transform=transform)
        picam2.configure(video_cfg)
        picam2.start()

        # Enable continuous autofocus on Camera Module 3 (ignored safely on fixed-focus sensors).
        try:
            picam2.set_controls({"AfMode": controls.AfModeEnum.Continuous})
        except Exception:
            pass

        if self.exposure is not None:
            # Picamera2 ExposureTime is in microseconds (e.g. 5000 = 5 ms, 10000 = 10 ms).
            exposure_us = max(100, int(round(self.exposure)))
            picam2.set_controls({"AeEnable": False, "ExposureTime": exposure_us})
            print(f"Picamera2 manual exposure locked: ExposureTime={exposure_us} us")

        self._picam2 = picam2

    def _open_usb_camera(self) -> None:
        is_linux = sys.platform.startswith("linux")
        is_windows = sys.platform.startswith("win")

        # Windows: DirectShow opens faster and honours resolution/FOURCC more reliably than MSMF.
        if is_linux:
            backends = [cv2.CAP_V4L2, cv2.CAP_ANY]
        elif is_windows:
            backends = [cv2.CAP_DSHOW, cv2.CAP_ANY]
        else:
            backends = [cv2.CAP_ANY]

        cap: cv2.VideoCapture | None = None
        for backend in backends:
            candidate = cv2.VideoCapture(self.camera_index, backend)
            if candidate.isOpened():
                cap = candidate
                break
            candidate.release()

        if cap is None:
            raise RuntimeError(
                f"Could not open USB camera index {self.camera_index} "
                "(try --camera 1, and close other apps using the webcam)"
            )

        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        if self.exposure is not None:
            # V4L2: 1 = manual. DirectShow: 0.25 = manual. Laptop webcams often ignore this entirely.
            manual_flag = 1 if is_linux else 0.25
            cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, manual_flag)
            cap.set(cv2.CAP_PROP_EXPOSURE, float(self.exposure))
            print(
                f"USB exposure lock requested: auto={cap.get(cv2.CAP_PROP_AUTO_EXPOSURE)}, "
                f"exposure={cap.get(cv2.CAP_PROP_EXPOSURE)} (driver-specific units; may be ignored)"
            )

        # Let auto-exposure / white balance settle and flush stale buffered frames.
        for _ in range(5):
            cap.read()

        self._cap = cap

    def read(self) -> tuple[bool, np.ndarray | None]:
        if self.use_picamera:
            if self._picam2 is None:
                return False, None
            frame = self._picam2.capture_array()
            if frame is None or frame.size == 0:
                return False, None
            return True, frame

        if self._cap is None:
            return False, None
        ret, frame = self._cap.read()
        if ret and frame is not None and self.flip_180:
            frame = cv2.rotate(frame, cv2.ROTATE_180)
        return ret, frame

    def release(self) -> None:
        if self._picam2 is not None:
            try:
                self._picam2.stop()
            finally:
                self._picam2.close()
                self._picam2 = None
        if self._cap is not None:
            self._cap.release()
            self._cap = None