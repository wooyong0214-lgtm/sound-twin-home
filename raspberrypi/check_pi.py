"""라즈베리파이 환경 점검 스크립트.

  python3 check_pi.py                  # 전체 점검
  python3 check_pi.py --skip-camera    # 카메라 없이
  python3 check_pi.py --skip-mic       # 마이크 없이

결과는 PASS / WARN / FAIL 로 출력하고, FAIL 이 하나라도 있으면 종료 코드 1 을 돌려준다.
"""

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DEVICE = os.path.join(HERE, "device")
THYME = os.path.join(HERE, "nCube-Thyme")
results = []


def report(status, name, detail=""):
    results.append(status)
    print(f"[{status}] {name}" + (f" - {detail}" if detail else ""))


def check(name, fn, warn_only=False):
    try:
        detail = fn()
        report("PASS", name, detail or "")
        return True
    except Exception as e:  # 점검 스크립트이므로 어떤 오류든 결과로 바꿔 보여 준다
        report("WARN" if warn_only else "FAIL", name, f"{type(e).__name__}: {e}")
        return False


def py_version():
    v = sys.version_info
    if v < (3, 9):
        raise RuntimeError(f"Python {v.major}.{v.minor} (3.9 이상 필요)")
    return f"Python {v.major}.{v.minor}.{v.micro}"


def imports():
    import cv2
    import mediapipe
    import numpy
    return f"numpy {numpy.__version__}, opencv {cv2.__version__}, mediapipe {mediapipe.__version__}"


def sounddevice_import():
    try:
        import sounddevice  # noqa: F401
    except OSError as e:
        raise RuntimeError(f"{e} (sudo apt install libportaudio2)")
    return "sounddevice OK"


def models():
    import numpy as np
    from mediapipe.tasks.python import BaseOptions, audio, vision
    from mediapipe.tasks.python.components.containers import AudioData
    import mediapipe as mp

    a = os.path.join(DEVICE, "models", "yamnet.tflite")
    g = os.path.join(DEVICE, "models", "gesture_recognizer.task")
    for f in (a, g):
        if not os.path.exists(f):
            raise FileNotFoundError(f"{f} 없음 (device/download_models.sh 실행)")
    opts = audio.AudioClassifierOptions(base_options=BaseOptions(model_asset_path=a),
                                        running_mode=audio.RunningMode.AUDIO_CLIPS, max_results=1)
    with audio.AudioClassifier.create_from_options(opts) as clf:
        res = clf.classify(AudioData.create_from_array(np.zeros(15600, np.float32), 16000))
        top = res[0].classifications[0].categories[0].category_name
    gopts = vision.GestureRecognizerOptions(base_options=BaseOptions(model_asset_path=g),
                                            running_mode=vision.RunningMode.IMAGE)
    with vision.GestureRecognizer.create_from_options(gopts) as rec:
        rec.recognize(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.zeros((240, 320, 3), np.uint8)))
    return f"YAMNet 무음 분류 결과 '{top}', Gesture Recognizer 로드 OK"


def mic(device):
    import numpy as np
    import sounddevice as sd
    inputs = [f"{i}:{d['name']}" for i, d in enumerate(sd.query_devices()) if d["max_input_channels"] > 0]
    if not inputs:
        raise RuntimeError("입력 장치가 없습니다 (USB 마이크 연결 확인)")
    dev = int(device) if device is not None and str(device).isdigit() else device
    rec = sd.rec(16000, samplerate=16000, channels=1, dtype="float32", device=dev)
    sd.wait()
    rms = float(np.sqrt(np.mean(rec ** 2)))
    return f"입력 장치 {inputs}, 1초 녹음 RMS {rms:.4f}" + (" (너무 조용함)" if rms < 1e-4 else "")


def camera(index):
    import cv2
    cap = cv2.VideoCapture(int(index) if str(index).isdigit() else index)
    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise RuntimeError(f"카메라 {index} 에서 프레임을 읽지 못함")
    return f"프레임 {frame.shape[1]}x{frame.shape[0]}"


def thyme_conf():
    node = shutil.which("node")
    if not node:
        raise RuntimeError("node 가 없습니다 (Node.js 설치)")
    if not os.path.isdir(os.path.join(THYME, "node_modules")):
        raise RuntimeError("nCube-Thyme/node_modules 없음 (cd nCube-Thyme && npm install)")
    out = subprocess.check_output(
        [node, "-e", "const c=require('./conf.js');console.log(JSON.stringify({host:c.cse.host,port:c.cse.port,"
                     "cse:c.cse.name,ae:c.ae.name,tas:c.ae.tasport,cnt:c.cnt.map(x=>x.name)}))"],
        cwd=THYME, text=True)
    conf = json.loads(out)
    if sorted(conf["cnt"]) != ["alert", "sound", "stats"]:
        raise RuntimeError(f"컨테이너가 sound, alert, stats 가 아님: {conf['cnt']}")
    return conf


def mobius_reachable(conf):
    url = f"http://{conf['host']}:{conf['port']}/{conf['cse']}"
    req = urllib.request.Request(url, headers={"Accept": "application/json", "X-M2M-RI": "check-pi",
                                               "X-M2M-Origin": "SCheckPi"})
    with urllib.request.urlopen(req, timeout=3) as r:
        body = json.load(r)
    return f"{url} 응답 OK (csi {body.get('m2m:cb', {}).get('csi')})"


def tas_listening(conf):
    with socket.create_connection(("127.0.0.1", int(conf["tas"])), timeout=2):
        pass
    return f"127.0.0.1:{conf['tas']} 접속 OK (nCube-Thyme 실행 중)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-camera", action="store_true")
    ap.add_argument("--skip-mic", action="store_true")
    ap.add_argument("--camera", default="0")
    ap.add_argument("--mic-device", default=None)
    a = ap.parse_args()

    print("== 라즈베리파이 환경 점검 ==")
    check("Python 버전", py_version)
    if check("파이썬 패키지 (numpy, opencv, mediapipe)", imports):
        check("MediaPipe 모델 로드와 추론", models)
    if not a.skip_mic and check("sounddevice / PortAudio", sounddevice_import):
        check("마이크 녹음", lambda: mic(a.mic_device))
    if not a.skip_camera:
        check("카메라", lambda: camera(a.camera))

    conf = {}

    def _conf():
        conf.update(thyme_conf())
        return f"Mobius {conf['host']}:{conf['port']}, AE {conf['ae']}, 컨테이너 {conf['cnt']}, TAS {conf['tas']}"

    if check("nCube-Thyme 설정 (conf.js)", _conf):
        check("Mobius 서버 접속", lambda: mobius_reachable(conf))
        check("TAS 포트 (nCube-Thyme 실행 여부)", lambda: tas_listening(conf), warn_only=True)

    fails = results.count("FAIL")
    print(f"== 결과: PASS {results.count('PASS')}, WARN {results.count('WARN')}, FAIL {fails} ==")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
