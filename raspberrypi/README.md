# 라즈베리파이 환경 (AIoT 디바이스)

라즈베리파이5에 이 폴더(`raspberrypi/`)를 통째로 복사해 쓴다.

| 경로 | 역할 |
| --- | --- |
| `nCube-Thyme/` | 제공된 nCube-Thyme-Nodejs 2.3.3. Mobius에 AE `SoundHome`과 컨테이너 `sound, alert, stats`를 만들고, TAS 포트 3105로 받은 데이터를 cin 으로 올린다 |
| `device/sound_alert.py` | 마이크 소리 분류, 카메라 제스처 인식, 알림 판정, TAS 전송 (실행 파일) |
| `device/alert_logic.py` | 판정과 알림 상태 관리 (카메라, 마이크와 무관한 순수 로직) |
| `device/sound_map.py` | YAMNet 클래스 -> 소리 이름, 중요도, 표시할 방 매핑표 |
| `device/tas_client.py` | TAS 소켓 클라이언트 (`facial_recognition.py`의 `send_cin` 을 옮김) |
| `device/test_alert_logic.py` | 판정 로직 단위 시험 |
| `device/download_models.sh` | MediaPipe 모델 2개 내려받기 |
| `device/facial_recognition_original.py` | 참고용 원본 (실행하지 않음) |
| `check_pi.py` | 이 환경 점검 스크립트 |

## 설치 (처음 한 번)

```bash
sudo apt install -y libportaudio2 nodejs npm
```

```bash
cd raspberrypi/nCube-Thyme
npm install
```

```bash
cd raspberrypi/device
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
./download_models.sh
```

`requirements.txt`는 `mediapipe>=1.2,<2` 하나만 적었다. mediapipe 1.x 가 opencv-contrib-python, numpy, sounddevice 를 함께 설치한다.
`opencv-python`을 따로 설치하면 `cv2`가 두 패키지에 겹치므로 넣지 않는다.
mediapipe 0.10.14 이하를 numpy 2 와 함께 쓰면 모델을 불러올 때 프로그램이 죽는 것을 시험에서 확인했다.

## 설정

`nCube-Thyme/conf.js`의 `cse.host`를 Mobius가 돌아가는 노트북의 IP로 바꾼다 (같은 공유기에 연결).

```js
cse.host        = '192.168.0.10';
```

## 실행

터미널 1:

```bash
cd raspberrypi/nCube-Thyme
node thyme.js
```

`TCP Server (...) for TAS is listening on port 3105`가 나오면 준비 끝.

터미널 2:

```bash
cd raspberrypi
device/venv/bin/python check_pi.py
```

FAIL 이 없으면 디바이스를 켠다.

```bash
cd raspberrypi/device
source venv/bin/activate
python3 sound_alert.py
```

| 옵션 | 설명 |
| --- | --- |
| `--mic-device 번호` | 마이크 장치 지정 (`check_pi.py` 출력의 입력 장치 번호) |
| `--camera 번호` 또는 `--camera 영상.mp4` | 카메라 번호, 또는 녹화 영상으로 제스처 시험 |
| `--no-camera` | 카메라 없이 실행 (콘솔에 `ack` 입력으로 확인) |
| `--no-window` | 화면 창 없이 실행 (SSH 접속) |
| `--flip` | 카메라 좌우 반전 |
| `--wav 파일.wav` | 마이크 대신 녹음 파일을 반복 재생해 분류 |
| `--simulate` | 콘솔에 `doorbell`, `fire_alarm`, `ack` 등을 입력해 가짜 이벤트 발생 (시연 보조용) |
| `--inject` | 마이크 인식은 그대로 두고 콘솔 입력으로도 가짜 이벤트를 넣음. 데모에서 화재경보 시뮬레이션에 씀 (기록에 `[SIM] ... 시뮬레이션 입력`이 남음) |
| `--dry-run` | Thyme 에 보내지 않고 전송 내용만 출력 |
| `--reset-stats` | 오늘 누적 횟수를 0부터 시작 (`device/stats_today.json`) |
| `--sustain-thr 0.25`, `--sustain-need 4` | 화재경보로 보는 `Alarm` 클래스의 기준 점수와, 최근 5회 중 그 점수를 넘어야 하는 횟수 |

카메라 창에서 `q` 종료, `a` 수동 확인. 엄지를 1초 들면 알림이 확인 처리된다.
콘솔에는 1초마다 `[AUDIO] Doorbell:0.82, ...` 처럼 상위 분류 결과가 나오므로, 시연 소리가 어떤 클래스로 잡히는지 보고 `sound_map.py`나 기준값을 조정한다.

## 시험

```bash
cd raspberrypi/device
python3 -m unittest test_alert_logic -v
```

## 참고

- 원본 `facial_recognition.py`처럼 `cv2.VideoCapture(0)`으로 카메라를 연다. USB 웹캠은 그대로 동작한다.
  라즈베리파이 카메라 모듈은 라즈베리파이5에서 `cv2.VideoCapture`로 바로 열리지 않을 수 있으니 `check_pi.py`의 카메라 항목으로 먼저 확인한다.
