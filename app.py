"""SurgicalCount live webcam pilot v1.2 (camera backend diagnosis). One gauze presented at a time.

This is a non-clinical research demonstration, not a validated surgical count.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

os.environ.setdefault("YOLO_AUTOINSTALL", "False")

import cv2
from ultralytics import YOLO


def audible_beep() -> None:
    try:
        if sys.platform == "win32":
            import winsound
            winsound.Beep(1400, 170)
        else:
            sys.stdout.write("\a")
            sys.stdout.flush()
    except Exception:
        pass


def beep_async() -> None:
    threading.Thread(target=audible_beep, daemon=True).start()


def draw_label(img, text: str, pos: tuple[int, int], scale=0.65, color=(255, 255, 255)):
    cv2.putText(img, text, pos, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(img, text, pos, cv2.FONT_HERSHEY_SIMPLEX, scale, color, 2, cv2.LINE_AA)


def box_iou(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> float:
    """Intersection over union between two detections on successive frames."""
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[2], b[2])
    y2 = min(a[3], b[3])
    intersection = max(0, x2 - x1) * max(0, y2 - y1)
    area_a = max(0, a[2] - a[0]) * max(0, a[3] - a[1])
    area_b = max(0, b[2] - b[0]) * max(0, b[3] - b[1])
    return intersection / max(area_a + area_b - intersection, 1)


def inside_scan_area(box: tuple[int, int, int, int], w: int, h: int) -> bool:
    """Count only detections whose centre is in the visible central scanning area."""
    x = (box[0] + box[2]) / 2
    y = (box[1] + box[3]) / 2
    return 0.12 * w <= x <= 0.88 * w and 0.16 * h <= y <= 0.88 * h


def is_black_frame(frame) -> bool:
    """A camera can return a successful read() but still supply an all-black image."""
    return frame is None or frame.size == 0 or (sum(cv2.mean(frame)[:3]) / 3.0) < 3.0


def open_camera(camera_id: int, backend: str, width: int, height: int):
    """Prefer Windows Media Foundation, validate *actual frames*, then try DirectShow."""
    modes = {
        "msmf": cv2.CAP_MSMF,
        "dshow": cv2.CAP_DSHOW,
    }
    order = ["msmf", "dshow"] if backend == "auto" else [backend]
    for name in order:
        print(f"Kamera deneniyor: ID={camera_id}, surucu={name.upper()}...", flush=True)
        cap = cv2.VideoCapture(camera_id, modes[name])
        if not cap.isOpened():
            cap.release()
            print(f"  {name.upper()}: kamera acilamadi")
            continue
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        # CAP_PROP_BUFFERSIZE is not supported by every camera driver.
        try:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except Exception:
            pass
        for attempt in range(15):
            ok, frame = cap.read()
            if ok and not is_black_frame(frame):
                mean_pixel = sum(cv2.mean(frame)[:3]) / 3.0
                print(f"  Kamera OK: {name.upper()}, {frame.shape[1]}x{frame.shape[0]}, ortalama piksel {mean_pixel:.1f}")
                return cap, frame, name
            time.sleep(0.04)
        cap.release()
        print(f"  {name.upper()}: kullanilabilir goruntu yok (bos/siyah kareler)")
    raise RuntimeError(
        "Kamera goruntusu alinamadi. Windows Kamera uygulamasini kontrol edin; "
        "--camera 1 veya --backend dshow/msmf ile deneyin."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="SurgicalCount - PC live webcam pilot")
    parser.add_argument("--model", default="best.pt", help="Model file, default best.pt")
    parser.add_argument("--camera", type=int, default=0, help="Camera ID, usually 0 or 1")
    parser.add_argument("--backend", choices=["auto", "msmf", "dshow"], default="auto",
                        help="Windows camera interface: auto first tries MSMF, then DSHOW")
    parser.add_argument("--conf", type=float, default=0.75, help="Detection confidence threshold (higher = fewer detections)")
    parser.add_argument("--imgsz", type=int, default=640, help="YOLO inference size (416/512/640)")
    parser.add_argument("--cooldown", type=float, default=2.0, help="Minimum seconds between counts")
    parser.add_argument("--clear-seconds", type=float, default=1.5,
                        help="Require no detections for this many seconds before next count")
    parser.add_argument("--stable-frames", type=int, default=5,
                        help="Consecutive consistent detection frames before a count")
    parser.add_argument("--stable-seconds", type=float, default=0.45,
                        help="Minimum consistent detection duration before counting")
    parser.add_argument("--min-box-area", type=float, default=0.008,
                        help="Minimum detection box area as fraction of image")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    args = parser.parse_args()

    if not 0 < args.conf < 1:
        parser.error("--conf must be between 0 and 1")
    if args.stable_frames < 1:
        parser.error("--stable-frames must be >= 1")
    if args.stable_seconds < 0:
        parser.error("--stable-seconds must be >= 0")
    if not 0 <= args.min_box_area < 1:
        parser.error("--min-box-area must be between 0 and 1")

    # PyInstaller EXE icinde __file__ gecici _MEIPASS dizinini gosterir.
    # Model ve kayitlar EXE ile ayni klasorde tutulmalidir.
    basedir = (Path(sys.executable).resolve().parent
               if getattr(sys, "frozen", False)
               else Path(__file__).resolve().parent)
    model_path = Path(args.model)
    if not model_path.is_absolute():
        model_path = basedir / model_path
    if not model_path.is_file():
        print("\nHATA: best.pt modeli bulunamadi!")
        print("Modeli bu klasore koy:", basedir)
        print("Aranan dosya:", model_path)
        raise SystemExit(1)

    try:
        import torch
        device = 0 if torch.cuda.is_available() else "cpu"
    except ImportError:
        device = "cpu"

    print("Model yukleniyor:", model_path)
    print("Cihaz:", "NVIDIA GPU" if device != "cpu" else "CPU")
    model = YOLO(str(model_path))
    # Windows OpenCV sometimes reports success while returning only black frames.
    # Test the actual frames, and fall back to another Windows camera backend.
    try:
        cap, first_frame, active_backend = open_camera(
            args.camera, args.backend, args.width, args.height)
    except RuntimeError as exc:
        print("HATA:", exc)
        raise SystemExit(2)
    pending_frame = first_frame
    alternate_retried = False
    black_streak = 0

    print("\nTUSLAR: Q/ESC=Kapat | S=Ham kare kaydet | +=Sayac +1 | -=Sayac -1 | R=Sifirla | P=Duraklat")
    print("YUKARI OK = Daha HASSAS (esik azalir); ASAGI OK = Daha SECICI (esik artar)")
    print(f"KAMERA: ID={args.camera}, aktif surucu={active_backend.upper()} (secenek: --backend msmf/dshow)")
    print("C = Sayimi yeniden etkinlestir | Kutu ortasi tarama alaninda olmali")
    print("Not: Kilit suresinden sonra bez kadrajdan cikarilmali. Tek tek okutma icindir.\n")

    count = 0
    conf = args.conf
    state = "READY"  # READY -> COOLDOWN -> WAIT_CLEAR -> READY
    last_count_at = float("-inf")
    clear_since: float | None = None
    positive_streak = 0
    streak_started: float | None = None
    last_candidate_box: tuple[int, int, int, int] | None = None
    paused = False
    events: list[list[str]] = []
    frame_num = 0
    last_loop_at = time.monotonic()
    display_fps = 0.0
    screenshot_dir = basedir / "ornek_kareler"
    window_title = "SurgicalCount | PC LIVE - research prototype"

    try:
        while True:
            if pending_frame is not None:
                raw, success = pending_frame, True
                pending_frame = None
            else:
                success, raw = cap.read()

            if not success or is_black_frame(raw):
                black_streak += 1
                if black_streak < 10:
                    continue
                if args.backend == "auto" and not alternate_retried:
                    print("UYARI: Kamera goruntusu siyahlasiyor, alternatif surucu deneniyor...")
                    cap.release()
                    alternative = "dshow" if active_backend == "msmf" else "msmf"
                    alternate_retried = True
                    try:
                        cap, pending_frame, active_backend = open_camera(
                            args.camera, alternative, args.width, args.height)
                        black_streak = 0
                        continue
                    except RuntimeError as exc:
                        print("HATA:", exc)
                        break
                print("HATA: Kameradan goruntu gelmiyor. Windows Kamera uygulamasini kontrol edin.")
                break
            black_streak = 0

            t = time.monotonic()
            dt = max(t - last_loop_at, 1e-6)
            display_fps = (0.8 * display_fps + 0.2 / dt) if frame_num else (1 / dt)
            last_loop_at = t
            frame_num += 1

            result = model.predict(raw, conf=conf, imgsz=args.imgsz, device=device, verbose=False)[0]
            display = raw.copy()
            h_raw, w_raw = raw.shape[:2]
            detected = 0
            valid_candidates: list[tuple[tuple[int, int, int, int], float]] = []
            # Draw scan zone: only boxes centred inside here may be counted.
            zone_lt = (round(.12 * w_raw), round(.16 * h_raw))
            zone_rb = (round(.88 * w_raw), round(.88 * h_raw))
            cv2.rectangle(display, zone_lt, zone_rb, (255, 210, 65), 1)
            if result.boxes is not None:
                xyxy = result.boxes.xyxy.cpu().numpy()
                scores = result.boxes.conf.cpu().numpy()
                for box, score in zip(xyxy, scores):
                    coords = tuple(int(v) for v in box)
                    x1, y1, x2, y2 = coords
                    detected += 1
                    area_ratio = max(0, x2-x1) * max(0, y2-y1) / max(w_raw * h_raw, 1)
                    is_valid = (inside_scan_area(coords, w_raw, h_raw)
                                and area_ratio >= args.min_box_area)
                    if is_valid:
                        valid_candidates.append((coords, float(score)))
                    color = (50, 225, 50) if is_valid else (60, 150, 255)
                    cv2.rectangle(display, (x1, y1), (x2, y2), color, 2)
                    draw_label(display, f"GAUZE {score:.2f}" if is_valid else f"IGNORED {score:.2f}",
                               (x1, max(y1 - 9, 24)), 0.53, color)

            # Candidate must remain in almost the same place for several frames
            # AND a minimum time interval. This limits (but cannot remove) false positives.
            selected_score = 0.0
            if not paused:
                if state == "READY":
                    if valid_candidates:
                        if last_candidate_box is None:
                            candidate = max(valid_candidates, key=lambda item: item[1])
                        else:
                            candidate = max(valid_candidates,
                                            key=lambda item: box_iou(item[0], last_candidate_box))
                        coords, selected_score = candidate
                        overlap = box_iou(coords, last_candidate_box) if last_candidate_box else 0.0
                        if last_candidate_box is not None and overlap >= 0.30:
                            positive_streak += 1
                        else:
                            positive_streak = 1
                            streak_started = t
                        last_candidate_box = coords
                    else:
                        positive_streak = 0
                        streak_started = None
                        last_candidate_box = None

                    if (positive_streak >= args.stable_frames
                            and streak_started is not None
                            and t - streak_started >= args.stable_seconds):
                        count += 1
                        last_count_at = t
                        positive_streak = 0
                        streak_started = None
                        last_candidate_box = None
                        clear_since = None
                        state = "COOLDOWN"
                        beep_async()
                        events.append([datetime.now().isoformat(timespec="seconds"), "AUTO", str(count),
                                       f"{selected_score:.3f}"])
                        print(f"SAYILDI: {count} (confidence={selected_score:.2f})")
                elif state == "COOLDOWN":
                    if t - last_count_at >= args.cooldown:
                        state = "WAIT_CLEAR"
                        clear_since = t if not valid_candidates else None
                elif state == "WAIT_CLEAR":
                    if valid_candidates:
                        clear_since = None
                    elif clear_since is None:
                        clear_since = t
                    elif t - clear_since >= args.clear_seconds:
                        state = "READY"
                        positive_streak = 0
                        streak_started = None
                        last_candidate_box = None
                        clear_since = None

            h, w = display.shape[:2]
            cv2.rectangle(display, (0, 0), (w, 124), (18, 18, 18), -1)
            draw_label(display, f"TOTAL GAUZE: {count}", (12, 33), 0.83, (120, 255, 120))
            if paused:
                status = "PAUSED"
            elif state == "READY":
                status = f"READY | verifying {positive_streak}/{args.stable_frames}" if positive_streak else "READY - show 1 gauze"
            elif state == "COOLDOWN":
                status = f"LOCKED {max(0., args.cooldown - (t-last_count_at)):.1f}s"
            else:
                if clear_since is None:
                    status = "REMOVE GAUZE FROM CAMERA"
                else:
                    status = f"EMPTY {max(0., args.clear_seconds-(t-clear_since)):.1f}s"
            draw_label(display, status, (12, 65), 0.59,
                       (0, 225, 255) if state != "READY" else (130, 240, 130))
            draw_label(display, f"Boxes:{detected} Valid:{len(valid_candidates)} Conf:{conf:.2f} FPS:{display_fps:.1f}",
                       (12, 93), 0.53)
            draw_label(display, "UP: more sensitive | DOWN: fewer detections | S: save",
                       (9, h - 32), 0.43)
            draw_label(display, "Q: quit  R: reset  P: pause  +/-: manual count",
                       (9, h - 13), 0.43)

            cv2.imshow(window_title, display)
            # waitKeyEx preserves extended Windows arrow-key scan codes.
            key = cv2.waitKeyEx(1)
            if key in (ord("q"), ord("Q"), 27):
                break
            elif key in (ord("s"), ord("S")):
                screenshot_dir.mkdir(exist_ok=True)
                name = datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".jpg"
                out = screenshot_dir / name
                cv2.imwrite(str(out), raw)
                print("Etiketsiz ham kare kaydedildi:", out)
            elif key in (ord("+"), ord("=")):
                count += 1
                beep_async()
                events.append([datetime.now().isoformat(timespec="seconds"), "MANUAL_PLUS", str(count), ""])
            elif key in (ord("-"), ord("_")):
                count = max(0, count - 1)
                events.append([datetime.now().isoformat(timespec="seconds"), "MANUAL_MINUS", str(count), ""])
            elif key in (ord("r"), ord("R")):
                count = 0
                state = "READY"
                positive_streak = 0
                streak_started = None
                last_candidate_box = None
                clear_since = None
                events.append([datetime.now().isoformat(timespec="seconds"), "RESET", str(count), ""])
            elif key in (ord("p"), ord("P")):
                paused = not paused
            elif key in (2490368, 65362):  # UP arrow: increase sensitivity (lower confidence threshold)
                conf = max(.05, round(conf - .05, 2))
                positive_streak = 0
                streak_started = None
                last_candidate_box = None
                print(f"Hassasiyet ARTIRILDI | guven esigi: {conf:.2f}")
            elif key in (2621440, 65364):  # DOWN arrow: reduce sensitivity (higher confidence threshold)
                conf = min(.95, round(conf + .05, 2))
                positive_streak = 0
                streak_started = None
                last_candidate_box = None
                print(f"Hassasiyet AZALTILDI | guven esigi: {conf:.2f}")
            elif key in (ord("c"), ord("C")):
                # Explicit manual rearm option, useful after a missed clear transition.
                if t - last_count_at >= args.cooldown:
                    state = "READY"
                    positive_streak = 0
                    streak_started = None
                    last_candidate_box = None
                    clear_since = None
    finally:
        cap.release()
        cv2.destroyAllWindows()
        if events:
            logs_dir = basedir / "sayim_kayitlari"
            logs_dir.mkdir(exist_ok=True)
            log_path = logs_dir / ("sayim_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".csv")
            with log_path.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "event", "total", "confidence"])
                writer.writerows(events)
            print("Sayim kaydi:", log_path)
        print("Program kapandi.")


if __name__ == "__main__":
    main()
