"""소리 인식 기반 생활 알림 AIoT 디바이스 (라즈베리파이5).

facial_recognition.py 를 바탕으로 다음을 바꿨다.
  - 표정 인식(Haar + Keras 모델)  ->  MediaPipe Gesture Recognizer (Thumb_Up = 알림 확인)
  - 마이크 입력 스레드 추가        ->  MediaPipe Audio Classifier (YAMNet) 로 생활 소리 분류
  - send_cin("emotion", ...)      ->  sound / alert / stats 컨테이너로 전송 (nCube-Thyme TAS 3105)

실행 예)
  python3 sound_alert.py                      # 마이크 + 카메라
  python3 sound_alert.py --no-camera          # 마이크만 (알림 확인은 콘솔에서 'ack' 입력)
  python3 sound_alert.py --wav doorbell.wav   # 녹음 파일로 시험
  python3 sound_alert.py --simulate           # 콘솔에 소리 이름을 입력해 가짜 이벤트 발생
  python3 sound_alert.py --dry-run --simulate # Thyme 없이 전송 내용만 출력
  python3 sound_alert.py --no-window          # 화면 없이 실행 (SSH)
  python3 sound_alert.py --camera clip.mp4    # 녹화 영상으로 제스처 시험
"""

import argparse
import json
import os
import queue
import sys
import threading
import time
import wave

import numpy as np

from alert_logic import AlertLogic
from sound_map import CLASS_TO_KEY, SOUNDS
from tas_client import TasClient

SAMPLE_RATE = 16000
WINDOW_SEC = 0.975                    # YAMNet 입력 길이
BLOCK = int(SAMPLE_RATE * WINDOW_SEC)  # 15600 샘플

HERE = os.path.dirname(os.path.abspath(__file__))


def parse_args():
    p = argparse.ArgumentParser(description="Sound Home AIoT device")
    p.add_argument("--tas-host", default="127.0.0.1")
    p.add_argument("--tas-port", type=int, default=3105)
    p.add_argument("--audio-model", default=os.path.join(HERE, "models", "yamnet.tflite"))
    p.add_argument("--gesture-model", default=os.path.join(HERE, "models", "gesture_recognizer.task"))
    p.add_argument("--mic-device", default=None, help="sounddevice 입력 장치 번호 또는 이름")
    p.add_argument("--camera", default="0",
                   help="cv2.VideoCapture 카메라 번호, 또는 시험용 동영상 파일 경로")
    p.add_argument("--no-window", action="store_true",
                   help="카메라 화면 창을 띄우지 않는다 (SSH 접속, 화면 없는 실행)")
    p.add_argument("--no-camera", action="store_true", help="카메라와 제스처 인식을 끈다")
    p.add_argument("--wav", default=None, help="마이크 대신 WAV 파일을 반복 재생해 분류")
    p.add_argument("--simulate", action="store_true",
                   help="마이크 대신 콘솔 입력(doorbell, fire_alarm ...)으로 소리 이벤트를 만든다")
    p.add_argument("--inject", action="store_true",
                   help="마이크 인식은 그대로 두고 콘솔 입력으로도 소리 이벤트를 넣는다 (시연에서 화재경보 시뮬레이션)")
    p.add_argument("--dry-run", action="store_true", help="Thyme 에 보내지 않고 출력만 한다")
    p.add_argument("--stats-file", default=os.path.join(HERE, "stats_today.json"),
                   help="오늘의 소리별 누적 횟수를 저장하는 파일 (날짜가 바뀌면 0부터)")
    p.add_argument("--reset-stats", action="store_true", help="오늘 누적 횟수를 0으로 시작")
    p.add_argument("--min-print", type=float, default=0.3, help="콘솔에 출력할 최소 점수")
    p.add_argument("-fl", "--flip", action="store_true", help="카메라 영상을 좌우 반전")
    p.add_argument("--emergency-thr", type=float, default=0.4, help="긴급 소리 알림 기준 점수")
    p.add_argument("--normal-thr", type=float, default=0.5, help="중요/생활 소리 알림 기준 점수")
    p.add_argument("--strong-thr", type=float, default=0.7, help="중요/생활 소리를 한 번에 알리는 점수")
    p.add_argument("--cooldown", type=float, default=10.0, help="같은 소리 재알림 금지 시간(초)")
    p.add_argument("--escalate-after", type=float, default=30.0, help="긴급 알림 미확인 시 단계 상향 간격(초)")
    p.add_argument("--sustain-thr", type=float, default=0.25,
                   help="화재경보로 보는 Alarm 클래스의 기준 점수 (이어질 때만 인정)")
    p.add_argument("--sustain-need", type=int, default=4,
                   help="최근 5회 분류 중 Alarm 이 기준 점수 이상이어야 하는 횟수")
    return p.parse_args()


# ------------------------------------------------------------------ 오디오 입력
def mic_blocks(q, device, stop):
    import sounddevice as sd

    def cb(indata, frames, t, status):
        if status:
            print("[MIC]", status, file=sys.stderr)
        q.put(indata[:, 0].copy())

    dev = int(device) if device is not None and str(device).isdigit() else device
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                        blocksize=BLOCK, device=dev, callback=cb):
        print("[MIC] recording at 16kHz mono")
        while not stop.is_set():
            time.sleep(0.1)


def wav_blocks(q, path, stop):
    with wave.open(path, "rb") as w:
        sr, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    dtype = {1: np.uint8, 2: np.int16, 4: np.int32}[sw]
    x = np.frombuffer(raw, dtype=dtype).astype(np.float32)
    if sw == 1:
        x = (x - 128.0) / 128.0
    else:
        x /= float(np.iinfo(dtype).max)
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    if sr != SAMPLE_RATE:
        n = int(len(x) * SAMPLE_RATE / sr)
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
    print(f"[WAV] {path} ({len(x) / SAMPLE_RATE:.1f}s) 반복 재생")
    while not stop.is_set():
        for i in range(0, len(x) - BLOCK + 1, BLOCK):
            if stop.is_set():
                return
            q.put(x[i:i + BLOCK])
            time.sleep(WINDOW_SEC)


def audio_worker(args, logic, lock, state, stop):
    from mediapipe.tasks.python import BaseOptions, audio
    from mediapipe.tasks.python.components.containers import AudioData

    opts = audio.AudioClassifierOptions(
        base_options=BaseOptions(model_asset_path=args.audio_model),
        running_mode=audio.RunningMode.AUDIO_CLIPS,
        max_results=10, score_threshold=0.1)  # Alarm 이 Telephone, Ringtone 뒤에 밀려도 판정에 들어가도록
    q = queue.Queue(maxsize=8)
    src = wav_blocks if args.wav else mic_blocks
    src_arg = args.wav if args.wav else args.mic_device
    threading.Thread(target=src, args=(q, src_arg, stop), daemon=True).start()

    with audio.AudioClassifier.create_from_options(opts) as clf:
        while not stop.is_set():
            try:
                block = q.get(timeout=0.5)
            except queue.Empty:
                continue
            results = clf.classify(AudioData.create_from_array(block.astype(np.float32), SAMPLE_RATE))
            if not results:
                continue
            cats = [(c.category_name, float(c.score)) for c in results[0].classifications[0].categories]
            state["top"] = cats[:3]
            state["rms"] = float(np.sqrt(np.mean(block ** 2)))
            shown = [f"{n}:{s:.2f}" for n, s in cats if s >= args.min_print]
            if shown:
                print("[AUDIO]", ", ".join(shown))
            with lock:
                logic.update_sound(cats)


def simulate_worker(logic, lock, stop):
    """콘솔에서 소리 key 를 입력하면 해당 소리를 3회(약 3초) 들은 것처럼 넣는다."""
    keys = ", ".join(SOUNDS)
    print(f"[SIM] 입력 가능: {keys}, ack, quit")
    first_class = {key: info["classes"][0] for key, info in SOUNDS.items()}
    while not stop.is_set():
        try:
            line = input().strip()
        except EOFError:
            return
        if line in ("quit", "q"):
            stop.set()
            return
        if line == "ack":
            with lock:
                logic.ack()
            continue
        if line not in first_class:
            print(f"[SIM] 알 수 없는 입력: {line}")
            continue
        print(f"[SIM] {line} 시뮬레이션 입력 (마이크로 들은 소리가 아님)", flush=True)
        for _ in range(3):
            with lock:
                logic.update_sound([(first_class[line], 0.9)])
            time.sleep(WINDOW_SEC)


def console_worker(logic, lock, stop):
    """카메라 없이 실행할 때 콘솔에서 'ack' 로 알림을 확인 처리한다."""
    print("[CONSOLE] 'ack' 입력 = 알림 확인, 'quit' = 종료")
    while not stop.is_set():
        try:
            line = input().strip()
        except EOFError:
            return
        if line == "ack":
            with lock:
                logic.ack()
        elif line in ("quit", "q"):
            stop.set()


# ------------------------------------------------------------------ 화면 표시
def draw_overlay(cv2, frame, logic, state):
    a = logic.active
    lines = []
    top = state.get("top") or []
    if top:
        lines.append("Sound: " + ", ".join(f"{n[:18]} {s:.2f}" for n, s in top))
    if a and a["state"] == "active":
        info = SOUNDS[a["sound"]]
        lines.append(f"ALERT: {info['en']} @ {a['room']} (stage {a['stage']})")
        color = {3: (0, 0, 255), 2: (0, 215, 255), 1: (0, 200, 0)}[a["level_no"]]
    elif a and a["state"] == "acked":
        lines.append(f"Acked: {SOUNDS[a['sound']]['en']}")
        color = (200, 200, 200)
    else:
        lines.append("No alert")
        color = (200, 200, 200)
    lines.append(f"Gesture: {logic.last_gesture}  (Thumb_Up 1s = acknowledge)")
    lines.append(f"Mic level: {state.get('rms', 0):.3f}")

    cv2.rectangle(frame, (0, 0), (frame.shape[1], 24 * len(lines) + 10), (0, 0, 0), -1)
    for i, text in enumerate(lines):
        c = color if text.startswith(("ALERT", "Acked", "No alert")) else (255, 255, 255)
        cv2.putText(frame, text, (10, 24 * (i + 1)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, c, 2, cv2.LINE_AA)


def camera_loop(args, logic, lock, state, stop):
    import cv2
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision

    opts = vision.GestureRecognizerOptions(
        base_options=BaseOptions(model_asset_path=args.gesture_model),
        running_mode=vision.RunningMode.VIDEO, num_hands=1)
    is_file = not str(args.camera).isdigit()
    cap = cv2.VideoCapture(args.camera if is_file else int(args.camera))
    if not cap.isOpened():
        print(f"[CAM] 카메라/영상 '{args.camera}' 을 열지 못했습니다. --camera 값을 확인하세요.")
    frame_gap = 1.0 / (cap.get(cv2.CAP_PROP_FPS) or 30.0) if is_file else 0.0
    t0 = time.time()
    with vision.GestureRecognizer.create_from_options(opts) as rec:
        while not stop.is_set():
            t_frame = time.time()
            ret, frame = cap.read()
            if not ret:
                if is_file:
                    print("[CAM] 영상 파일 끝")
                    break
                print("[CAM] 프레임을 읽지 못했습니다. --camera 번호를 확인하세요.")
                time.sleep(0.5)
                continue
            if args.flip:
                frame = cv2.flip(frame, 1)

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            res = rec.recognize_for_video(image, int((time.time() - t0) * 1000))
            gesture = res.gestures[0][0].category_name if res.gestures else "None"

            with lock:
                if logic.update_gesture(gesture):
                    print("[GESTURE] Thumb_Up -> 알림 확인")
                logic.tick()

            if is_file:  # 영상 파일은 원래 속도로 재생해 1초 유지 조건이 실제와 같게 한다
                time.sleep(max(0.0, frame_gap - (time.time() - t_frame)))
            if args.no_window:
                continue
            draw_overlay(cv2, frame, logic, state)
            cv2.imshow("Sound Home - AIoT device", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                stop.set()
            elif key == ord("a"):
                with lock:
                    logic.ack()
    cap.release()
    if not args.no_window:
        cv2.destroyAllWindows()


# ------------------------------------------------------------------ 오늘 누적 횟수 저장
def load_counts(path, reset):
    """같은 날짜에 저장된 누적 횟수가 있으면 불러온다. 프로그램을 다시 켜도 하루 기록이 이어진다."""
    if reset or not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        if saved.get("date") == time.strftime("%Y-%m-%d"):
            return saved.get("counts")
    except (OSError, ValueError) as e:
        print(f"[STATS] {path} 를 읽지 못해 0부터 셉니다 ({e})")
    return None


def save_counts(path, counts):
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"date": time.strftime("%Y-%m-%d"), "counts": counts}, f, ensure_ascii=False)
        os.replace(tmp, path)
    except OSError as e:
        print(f"[STATS] 저장 실패: {e}")


# ------------------------------------------------------------------ main
def main():
    args = parse_args()
    tas = TasClient(args.tas_host, args.tas_port, dry_run=args.dry_run)
    tas.connect()

    lock = threading.Lock()
    def emit(cnt, con):
        tas.send_cin(cnt, con)
        if cnt == "stats":
            save_counts(args.stats_file, con["counts"])

    logic = AlertLogic(emit=emit, counts=load_counts(args.stats_file, args.reset_stats), emergency_thr=args.emergency_thr, normal_thr=args.normal_thr,
                       strong_thr=args.strong_thr, cooldown=args.cooldown,
                       escalate_after=args.escalate_after,
                       sustain_thr=args.sustain_thr, sustain_need=args.sustain_need)
    logic.start()

    stop = threading.Event()
    state = {}

    if args.simulate:
        threading.Thread(target=simulate_worker, args=(logic, lock, stop), daemon=True).start()
    else:
        threading.Thread(target=audio_worker, args=(args, logic, lock, state, stop), daemon=True).start()
        if args.inject:
            threading.Thread(target=simulate_worker, args=(logic, lock, stop), daemon=True).start()
        elif args.no_camera:
            threading.Thread(target=console_worker, args=(logic, lock, stop), daemon=True).start()

    try:
        if args.no_camera:
            while not stop.is_set():
                with lock:
                    logic.tick()
                time.sleep(0.2)
        else:
            camera_loop(args, logic, lock, state, stop)
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()


if __name__ == "__main__":
    main()
