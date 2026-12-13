#!/usr/bin/env bash
# 라즈베리파이에서 한 번 실행하는 설치 스크립트 (노트북에서 ssh 로 실행해도 된다).
#   ~/sound-twin-home/remote/pi_setup.sh 192.168.137.1          # 인자: Mobius 가 도는 노트북 IP
#   ~/sound-twin-home/remote/pi_setup.sh 192.168.137.1 --vnc    # 노트북에서 파이 화면을 보도록 VNC 도 켬
# 다시 실행해도 이미 끝난 단계는 건너뛴다.
set -euo pipefail

LAPTOP_IP="${1:-}"
WANT_VNC="${2:-}"
ROOT="$HOME/sound-twin-home/raspberrypi"
cd "$ROOT"

echo "== 1. 시스템 패키지 =="
PKGS="libportaudio2 libegl1 libgles2 python3-venv tmux"
# NodeSource 판 node 에는 npm 이 들어 있고 데비안 npm 패키지와 충돌하므로, node 가 없을 때만 설치한다
command -v node >/dev/null && command -v npm >/dev/null || PKGS="$PKGS nodejs npm"
if sudo -n true 2>/dev/null; then
    sudo apt-get update -qq
    sudo apt-get install -y -qq $PKGS
else
    echo "sudo 가 비밀번호를 요구합니다. 파이에서 직접 실행하세요: sudo apt-get install -y $PKGS"
    exit 2
fi

echo "== 2. nCube-Thyme (npm install) =="
(cd nCube-Thyme && npm install --no-audit --no-fund)

if [ -n "$LAPTOP_IP" ]; then
    sed -i -E "s/^(cse\.host[[:space:]]*=[[:space:]]*)'[^']*'/\1'${LAPTOP_IP}'/" nCube-Thyme/conf.js
    echo "conf.js cse.host -> $(grep -E '^cse\.host' nCube-Thyme/conf.js)"
fi

echo "== 3. 파이썬 venv 와 mediapipe =="
cd device
[ -d venv ] || python3 -m venv venv
venv/bin/pip install -q --upgrade pip
venv/bin/pip install -q -r requirements.txt
venv/bin/python -c "import mediapipe, numpy, cv2, sounddevice; print('mediapipe', mediapipe.__version__, 'numpy', numpy.__version__, 'cv2', cv2.__version__)"

echo "== 4. 모델 파일 =="
if [ -s models/yamnet.tflite ] && [ -s models/gesture_recognizer.task ]; then
    ls -l models
else
    bash download_models.sh
fi

echo "== 5. 단위 시험 =="
venv/bin/python -m unittest test_alert_logic 2>&1 | tail -3

if [ "$WANT_VNC" = "--vnc" ]; then
    echo "== 6. VNC 켜기 =="
    sudo raspi-config nonint do_vnc 0 && echo "VNC 켜짐 (노트북에서 VNC 뷰어로 이 파이 IP 에 접속)"
fi

echo "== 설치 끝: $(python3 --version), $(node --version), $(uname -m) =="
