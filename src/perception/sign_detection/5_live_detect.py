from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import cv2
from ultralytics import YOLO

import config
from camera_source import CameraSource
from hsv_traffic_light import (
    COLOR_BGR,
    TrafficLightSmoother,
    classify_traffic_light,
    load_hsv_config,
)

# Number of frames buffered before opening VideoWriter so output FPS matches real throughput
VIDEO_WARMUP_FRAMES = 5


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Live Pi Camera Module 3 / USB camera sign detection + smoothed HSV traffic light classifier."
    )
    parser.add_argument(
        "--model", type=str, default=None, help="Path to best.pt or best_ncnn_model/"
    )
    parser.add_argument(
        "--name",
        type=str,
        default=config.DEFAULT_RUN_NAME,
        help="Training run name (used if --model omitted)",
    )
    parser.add_argument(
        "--picamera",
        action="store_true",
        help="Use Raspberry Pi CSI Camera Module via Picamera2 instead of USB webcam",
    )
    parser.add_argument("--camera", type=int, default=0, help="Camera index (default 0)")
    parser.add_argument("--width", type=int, default=640, help="Capture frame width")
    parser.add_argument("--height", type=int, default=480, help="Capture frame height")
    parser.add_argument(
        "--flip",
        action="store_true",
        help="Rotate camera feed 180 degrees if mounted upside down",
    )
    parser.add_argument(
        "--imgsz",
        type=int,
        default=config.IMAGE_SIZE,
        help="Inference image size (must match export size for NCNN)",
    )
    parser.add_argument(
        "--conf",
        type=float,
        default=config.CONF_THRESHOLD,
        help="Confidence threshold",
    )
    parser.add_argument(
        "--iou",
        type=float,
        default=config.IOU_THRESHOLD,
        help="NMS IoU threshold (may be ignored by NMS-free YOLO26 heads)",
    )
    parser.add_argument(
        "--device",
        type=str,
        default=None,
        help="Device: 0, cpu, etc. (ignored for NCNN, which runs on CPU)",
    )
    parser.add_argument(
        "--hsv-config",
        type=Path,
        default=config.HSV_CONFIG_PATH,
        help="Path to hsv_config.json",
    )
    parser.add_argument(
        "--disable-hsv",
        action="store_true",
        help="Run YOLO detection only without HSV color classification",
    )
    parser.add_argument(
        "--smooth-frames",
        type=int,
        default=5,
        help="Majority-vote history length per traffic light (default 5)",
    )
    parser.add_argument(
        "--log-interval",
        type=float,
        default=1.0,
        help="Minimum seconds between terminal detection logs (0 = every frame)",
    )
    parser.add_argument(
        "--exposure",
        type=float,
        default=None,
        help="Optional fixed manual exposure (microseconds for --picamera, e.g. 8000)",
    )
    parser.add_argument(
        "--use-saved-exposure",
        action="store_true",
        help="Apply camera_exposure saved in hsv_config.json if --exposure is omitted",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Disable GUI window (use over SSH on Raspberry Pi)",
    )
    parser.add_argument(
        "--save-video",
        type=Path,
        default=None,
        help="Optional MP4 path to record annotated demo video",
    )
    return parser.parse_args()


def open_video_writer(out_path: Path, frame_shape: tuple[int, ...], fps: float) -> cv2.VideoWriter:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    height, width = frame_shape[:2]
    safe_fps = max(1.0, round(fps, 2))
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(out_path), fourcc, safe_fps, (width, height))
    if not writer.isOpened():
        print(f"Warning: could not open VideoWriter at {out_path} with mp4v codec.")
    else:
        print(f"Recording video to {out_path} ({width}x{height} @ {safe_fps:.2f} FPS)")
    return writer


def main() -> None:
    args = parse_args()
    model_path = Path(args.model) if args.model else config.default_best_weights(args.name)
    if not model_path.exists():
        print(f"ERROR: Model not found at {model_path}", file=sys.stderr)
        sys.exit(1)

    hsv_cfg = load_hsv_config(args.hsv_config)
    use_hsv = not args.disable_hsv
    target_tl = config.TRAFFIC_LIGHT_CLASS.lower()

    exposure = args.exposure
    if exposure is None and args.use_saved_exposure and "camera_exposure" in hsv_cfg:
        exposure = float(hsv_cfg["camera_exposure"])

    is_ncnn = model_path.is_dir() or "ncnn" in model_path.name.lower()
    model = YOLO(str(model_path), task="detect")
    device = "cpu" if is_ncnn else config.get_device(args.device)

    names_obj = model.names
    class_names = list(names_obj.values()) if isinstance(names_obj, dict) else list(names_obj)
    print(f"Model classes ({len(class_names)}): {class_names}")
    if use_hsv and target_tl not in {str(n).lower() for n in class_names}:
        print(
            f"WARNING: class '{config.TRAFFIC_LIGHT_CLASS}' is not in the model's classes, so HSV color "
            "checking will never run. Fix TRAFFIC_LIGHT_CLASS in config.py to match the list above."
        )

    try:
        cap = CameraSource(
            use_picamera=args.picamera,
            camera_index=args.camera,
            width=args.width,
            height=args.height,
            exposure=exposure,
            flip_180=args.flip,
        )
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)

    smoother = TrafficLightSmoother(history=args.smooth_frames)
    writer: cv2.VideoWriter | None = None
    frame_buffer: list = []

    cam_kind = "Picamera2" if args.picamera else f"USB({args.camera})"
    print(
        f"Loaded {model_path} | camera={cam_kind} | device={device} | imgsz={args.imgsz} | "
        f"HSV={'ON' if use_hsv else 'OFF'} (history={args.smooth_frames})"
    )
    if is_ncnn:
        print(
            f"NCNN note: make sure --imgsz ({args.imgsz}) matches the export size "
            "(NCNN uses a static input shape)."
        )
    print("Press 'q' in the video window (or Ctrl+C in terminal) to stop.")

    ema_fps = 0.0
    prev_time: float | None = None
    last_log_time = 0.0

    try:
        while True:
            ret, frame = cap.read()
            if not ret or frame is None:
                print("Failed to read frame from camera.")
                break

            smoother.begin_frame()

            predict_kwargs = {
                "source": frame,
                "imgsz": args.imgsz,
                "conf": args.conf,
                "iou": args.iou,
                "verbose": False,
            }
            if not is_ncnn:
                predict_kwargs["device"] = device

            results = model.predict(**predict_kwargs)
            annotated = frame.copy()
            detections_log: list[str] = []

            if results[0].boxes is not None:
                for box in results[0].boxes:
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    label = model.names.get(cls_id, str(cls_id))
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    ix1, iy1, ix2, iy2 = int(x1), int(y1), int(x2), int(y2)

                    box_color = (255, 165, 0)
                    display_text = f"{label} {conf:.2f}"

                    if use_hsv and label.lower() == target_tl:
                        hsv_res = classify_traffic_light(frame, x1, y1, x2, y2, hsv_cfg)
                        cx = 0.5 * (x1 + x2)
                        cy = 0.5 * (y1 + y2)
                        tl_color = smoother.update(cx, cy, hsv_res["color"])
                        box_color = COLOR_BGR.get(tl_color, (180, 180, 180))
                        display_text = f"{label} [{tl_color.upper()}] {conf:.2f}"

                    detections_log.append(display_text)
                    cv2.rectangle(annotated, (ix1, iy1), (ix2, iy2), box_color, 2)
                    cv2.putText(
                        annotated,
                        display_text,
                        (ix1, max(20, iy1 - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.55,
                        box_color,
                        2,
                    )

            # Start FPS timing after the first frame so initial load/warmup doesn't skew ema_fps
            now = time.perf_counter()
            if prev_time is not None:
                inst_fps = 1.0 / max(now - prev_time, 1e-6)
                ema_fps = inst_fps if ema_fps == 0.0 else (0.85 * ema_fps + 0.15 * inst_fps)
            prev_time = now

            cv2.putText(
                annotated,
                f"FPS: {ema_fps:.1f}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.85,
                (0, 255, 0),
                2,
            )

            if detections_log and (args.log_interval <= 0.0 or (now - last_log_time) >= args.log_interval):
                print(f"[{ema_fps:4.1f} FPS] " + " | ".join(detections_log))
                last_log_time = now

            if args.save_video is not None:
                if writer is None:
                    frame_buffer.append(annotated)
                    if len(frame_buffer) >= VIDEO_WARMUP_FRAMES and ema_fps > 0.0:
                        writer = open_video_writer(args.save_video, annotated.shape, ema_fps)
                        if writer.isOpened():
                            for buffered in frame_buffer:
                                writer.write(buffered)
                        frame_buffer.clear()
                elif writer.isOpened():
                    writer.write(annotated)

            if not args.headless:
                cv2.imshow("BFMC Live Detection + HSV", annotated)
                if (cv2.waitKey(1) & 0xFF) == ord("q"):
                    break
    except KeyboardInterrupt:
        print("\nStopped by user.")
    finally:
        cap.release()
        if args.save_video is not None and writer is None and frame_buffer:
            fallback_fps = ema_fps if ema_fps > 0.0 else 10.0
            writer = open_video_writer(args.save_video, frame_buffer[0].shape, fallback_fps)
            if writer.isOpened():
                for buffered in frame_buffer:
                    writer.write(buffered)
            frame_buffer.clear()
        if writer is not None:
            saved_ok = writer.isOpened()
            writer.release()
            if saved_ok:
                print(f"Saved recorded video to: {args.save_video}")
        if not args.headless:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()