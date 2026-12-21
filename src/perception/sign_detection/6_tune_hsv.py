from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

import config
from camera_source import CameraSource
from hsv_traffic_light import build_color_masks, load_hsv_config, save_hsv_config


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Live OpenCV trackbar tuner for red, yellow, or green HSV bounds."
    )
    parser.add_argument(
        "--color",
        choices=["red", "yellow", "green"],
        required=True,
        help="Color band to tune",
    )
    parser.add_argument(
        "--picamera",
        action="store_true",
        help="Use Raspberry Pi CSI Camera Module via Picamera2 instead of USB webcam",
    )
    parser.add_argument("--camera", type=int, default=0, help="Camera index")
    parser.add_argument("--width", type=int, default=640, help="Capture frame width")
    parser.add_argument("--height", type=int, default=480, help="Capture frame height")
    parser.add_argument(
        "--flip",
        action="store_true",
        help="Rotate camera feed 180 degrees if mounted upside down",
    )
    parser.add_argument(
        "--exposure",
        type=float,
        default=None,
        help="Lock manual exposure (microseconds for --picamera, e.g. 8000)",
    )
    parser.add_argument(
        "--hsv-config",
        type=Path,
        default=config.HSV_CONFIG_PATH,
        help="JSON file to load/save",
    )
    return parser.parse_args()


def _noop(_value: int) -> None:
    pass


def main() -> None:
    args = parse_args()
    cfg = load_hsv_config(args.hsv_config)

    if args.exposure is None:
        print(
            "Tip: pass --exposure <val> (e.g. --exposure 8000 for --picamera) so LED bloom "
            "and room brightness shifts don't invalidate your HSV thresholds."
        )

    try:
        cap = CameraSource(
            use_picamera=args.picamera,
            camera_index=args.camera,
            width=args.width,
            height=args.height,
            exposure=args.exposure,
            flip_180=args.flip,
        )
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)

    win = f"HSV Tuner - {args.color.upper()} (s=save, q=quit)"
    cv2.namedWindow(win, cv2.WINDOW_NORMAL)

    if args.color == "red":
        low_upper = cfg["red"]["low_range"][1]
        high_lower = cfg["red"]["high_range"][0]
        cv2.createTrackbar("H_low_max (0-89)", win, int(low_upper[0]), 89, _noop)
        cv2.createTrackbar("H_high_min (90-179)", win, int(high_lower[0]), 179, _noop)
        cv2.createTrackbar("S_min", win, int(high_lower[1]), 255, _noop)
        cv2.createTrackbar("S_max", win, int(low_upper[1]), 255, _noop)
        cv2.createTrackbar("V_min", win, int(high_lower[2]), 255, _noop)
        cv2.createTrackbar("V_max", win, int(low_upper[2]), 255, _noop)
    else:
        lo, hi = cfg[args.color]["range"]
        cv2.createTrackbar("H_min", win, int(lo[0]), 179, _noop)
        cv2.createTrackbar("H_max", win, int(hi[0]), 179, _noop)
        cv2.createTrackbar("S_min", win, int(lo[1]), 255, _noop)
        cv2.createTrackbar("S_max", win, int(hi[1]), 255, _noop)
        cv2.createTrackbar("V_min", win, int(lo[2]), 255, _noop)
        cv2.createTrackbar("V_max", win, int(hi[2]), 255, _noop)

    print(f"Tuning '{args.color}'. Hold the lit {args.color} LED in front of the camera.")
    print("Tip: raise V_min (~150-180) to reject dull non-LED objects; lower exposure if LEDs bloom white.")
    print("Controls: press 's' to save to JSON, 'q' to quit.")

    try:
        while True:
            ret, frame = cap.read()
            if not ret or frame is None:
                print("Failed to read frame from camera.")
                break

            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

            if args.color == "red":
                h_low_max = cv2.getTrackbarPos("H_low_max (0-89)", win)
                h_high_min = max(90, cv2.getTrackbarPos("H_high_min (90-179)", win))
                s_min = cv2.getTrackbarPos("S_min", win)
                s_max = max(s_min, cv2.getTrackbarPos("S_max", win))
                v_min = cv2.getTrackbarPos("V_min", win)
                v_max = max(v_min, cv2.getTrackbarPos("V_max", win))
                cfg["red"] = {
                    "low_range": [[0, s_min, v_min], [h_low_max, s_max, v_max]],
                    "high_range": [[h_high_min, s_min, v_min], [179, s_max, v_max]],
                }
            else:
                h_min = cv2.getTrackbarPos("H_min", win)
                h_max = max(h_min, cv2.getTrackbarPos("H_max", win))
                s_min = cv2.getTrackbarPos("S_min", win)
                s_max = max(s_min, cv2.getTrackbarPos("S_max", win))
                v_min = cv2.getTrackbarPos("V_min", win)
                v_max = max(v_min, cv2.getTrackbarPos("V_max", win))
                cfg[args.color]["range"] = [[h_min, s_min, v_min], [h_max, s_max, v_max]]

            mask = build_color_masks(hsv, cfg)[args.color]
            isolated = cv2.bitwise_and(frame, frame, mask=mask)
            mask_bgr = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
            preview = np.hstack(
                [
                    cv2.resize(frame, (420, 315)),
                    cv2.resize(mask_bgr, (420, 315)),
                    cv2.resize(isolated, (420, 315)),
                ]
            )
            cv2.putText(
                preview,
                f"Pixels: {int(cv2.countNonZero(mask))}",
                (10, 26),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2,
            )
            cv2.imshow(win, preview)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("s"):
                if args.exposure is not None:
                    cfg["camera_exposure"] = float(args.exposure)
                saved = save_hsv_config(cfg, args.hsv_config)
                print(f"Saved '{args.color}' thresholds to {saved}: {cfg[args.color]}")
            elif key == ord("q"):
                break
    except KeyboardInterrupt:
        print("\nStopped by user.")
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()