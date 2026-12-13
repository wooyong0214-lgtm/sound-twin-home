"""시연 소리가 YAMNet 의 어떤 클래스로 잡히는지 시간 순으로 보는 도구 (파이에서 실행).

  녹음:  venv/bin/python sound_probe.py rec out.wav --mic-device 1 --max-sec 600   (Ctrl-C 로 끝냄)
  분석:  venv/bin/python sound_probe.py score out.wav [--top 6]

분석은 0.975 초 창을 0.5 초씩 옮기며 상위 클래스와, 매핑표(sound_map.py)에 들어 있거나
경보와 비슷한 클래스의 점수를 함께 보여 준다. 실행 위치: raspberrypi/device 폴더.
"""

import argparse
import os
import sys
import time
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DEVICE_DIR = os.path.join(os.path.expanduser("~"), "sound-twin-home", "raspberrypi", "device")
sys.path.insert(0, DEVICE_DIR)

SR = 16000
WIN = int(SR * 0.975)
HOP = SR // 2
WATCH = ["Alarm", "Buzzer", "Siren", "Telephone", "Alarm clock", "Beep, bleep", "Bell", "Chime",
         "Music", "Crying, sobbing", "Civil defense siren", "Reversing beeps"]


def rec(path, device, max_sec):
    import sounddevice as sd
    frames = []
    print(f"녹음 시작 {time.strftime('%H:%M:%S')} (최대 {max_sec}s, Ctrl-C 로 끝냄)", flush=True)
    try:
        with sd.InputStream(samplerate=SR, channels=1, dtype="float32", device=device) as st:
            t0 = time.time()
            while time.time() - t0 < max_sec:
                x, _ = st.read(SR // 2)
                frames.append(x[:, 0].copy())
                if len(frames) % 10 == 0:
                    rms = float(np.sqrt((np.concatenate(frames[-10:]) ** 2).mean()))
                    print(f"{len(frames) / 2:6.1f}s rms {rms:.4f}", flush=True)
    except KeyboardInterrupt:
        pass
    x = np.concatenate(frames) if frames else np.zeros(0, np.float32)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    print(f"저장 {path} ({len(x) / SR:.1f}s)")


def score(path, top):
    from mediapipe.tasks.python import BaseOptions, audio
    from mediapipe.tasks.python.components.containers import AudioData
    from sound_map import CLASS_TO_KEY

    with wave.open(path, "rb") as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
    if sr != SR:
        x = np.interp(np.linspace(0, len(x), int(len(x) * SR / sr), endpoint=False), np.arange(len(x)), x)
    model = os.path.join(DEVICE_DIR, "models", "yamnet.tflite")
    opts = audio.AudioClassifierOptions(base_options=BaseOptions(model_asset_path=model),
                                        running_mode=audio.RunningMode.AUDIO_CLIPS,
                                        max_results=-1, score_threshold=0.0)
    watch = set(CLASS_TO_KEY) | set(WATCH)
    best = {}
    with audio.AudioClassifier.create_from_options(opts) as clf:
        for start in range(0, max(1, len(x) - WIN + 1), HOP):
            blk = x[start:start + WIN]
            rms = float(np.sqrt((blk ** 2).mean()))
            res = clf.classify(AudioData.create_from_array(blk.astype(np.float32), SR))
            cats = res[0].classifications[0].categories
            s = {c.category_name: c.score for c in cats}
            tops = ", ".join(f"{c.category_name}:{c.score:.2f}" for c in cats[:top])
            hit = ", ".join(f"[{n}:{s[n]:.2f}]" for n in sorted(watch, key=lambda n: -s.get(n, 0))
                            if s.get(n, 0) >= 0.15)
            if cats[0].category_name != "Silence" or hit:
                print(f"{start / SR:6.1f}s rms {rms:.3f} | {tops} {hit}")
            for n in watch:
                best[n] = max(best.get(n, 0), s.get(n, 0))
    print("== 최고 점수 (0.1 이상) ==")
    for n, v in sorted(best.items(), key=lambda kv: -kv[1]):
        if v >= 0.1:
            print(f"  {n}: {v:.2f}" + (f"  -> {CLASS_TO_KEY[n]}" if n in CLASS_TO_KEY else ""))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rec")
    r.add_argument("path")
    r.add_argument("--mic-device", default=None)
    r.add_argument("--max-sec", type=float, default=600)
    s = sub.add_parser("score")
    s.add_argument("path")
    s.add_argument("--top", type=int, default=6)
    a = ap.parse_args()
    if a.cmd == "rec":
        dev = int(a.mic_device) if a.mic_device and a.mic_device.isdigit() else a.mic_device
        rec(a.path, dev, a.max_sec)
    else:
        score(a.path, a.top)


if __name__ == "__main__":
    main()
