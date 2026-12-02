# Sound Home: 소리 인식 기반 생활 알림 디지털 트윈 홈

노이즈캔슬링 이어폰을 낀 채 재택근무나 공부를 하다 보면 초인종, 노크, 주전자, 화재경보 같은 생활 소리를 놓치기 쉽다.
이 프로젝트는 라즈베리파이5의 마이크로 집 안 소리를 MediaPipe Audio Classifier(YAMNet)로 분류하고,
중요도에 따라 알림을 만들어 oneM2M 서버(Mobius)에 저장한 뒤, Minecraft 안의 집 모형(디지털 트윈)에 소리가 난 방을 표시한다.
사용자는 카메라 앞에서 엄지를 1초 이상 들어(MediaPipe Gesture Recognizer, Thumb_Up) 알림을 확인 처리한다.

```
[USB 마이크] -> Audio Classifier(YAMNet) -+
                                          +-> 소리 판정 / 알림 상태 관리 (device/sound_alert.py)
[카메라] ----> Gesture Recognizer --------+        |  TCP 3105, {"ctname","con"}<EOF>
                                                   v
                                     nCube-Thyme (TAS 서버 + oneM2M ADN-AE)
                                                   |  HTTP POST (oneM2M cin)
                                                   v
                         Mobius: /Mobius/SoundHome/{sound, alert, stats}
                          |                 |                       |
                    리소스브라우저     freeboard 대시보드     minecraft/mc_sound_twin.py
                                                                    |  mcpi (4711)
                                                                    v
                                                        Minecraft 디지털 트윈 하우스
```

## 폴더 구성

| 경로 | 실행 위치 | 내용 |
| --- | --- | --- |
| `nCube-Thyme/` | 라즈베리파이 | 제공된 nCube-Thyme-Nodejs 2.3.3. `conf.js`와 `http_adn.js`만 수정 |
| `device/` | 라즈베리파이 | 소리 인식, 제스처 인식, 알림 판정, TAS 전송 |
| `minecraft/` | PC | Mobius 최신값 조회, Minecraft 집 모형 짓기와 표시 |
| `freeboard/` | PC 브라우저 | 제공된 freeboard (수정 없음) |
| `dashboard/` | PC 브라우저 | freeboard 대시보드 설정 `sound_home_freeboard.json` |
| `tools/mock_mobius.py` | 아무 곳 | Mobius 없이 연결만 시험하는 최소 대역 서버 (시연용 아님) |

## 기반 코드에서 바꾼 점

- `nCube-Thyme/conf.js`
  - 예제 AE 이름 `SOPHIE_DEMO`(appid `measure_co2`)를 `SoundHome`(appid `sound_home`)으로 변경
  - 컨테이너 `tvoc, co2, temp`를 `sound, alert, stats`로 변경
  - 디바이스가 알림을 받을 일이 없어 구독(sub)을 만들지 않도록 비움
- `nCube-Thyme/http_adn.js`
  - `Content-Length`를 `bodyString.length`(글자 수)에서 `Buffer.byteLength(bodyString)`(바이트 수)로 수정.
    원본은 한글처럼 UTF-8로 여러 바이트인 글자가 들어가면 본문이 잘려 cin 생성이 실패한다.
- `device/facial_recognition_original.py` (참고용 원본) -> `device/sound_alert.py`
  - TAS 소켓으로 `{"ctname", "con"}<EOF>`를 보내는 `send_cin()` 구조는 `device/tas_client.py`로 옮겨 그대로 사용 (끊기면 재접속하도록 보강)
  - 카메라 캡처 루프와 `cv2.imshow` 화면은 유지
  - Haar cascade + Keras 표정 분류를 MediaPipe Gesture Recognizer로 교체 (Thumb_Up 1초 = 알림 확인)
  - 마이크 입력 스레드와 MediaPipe Audio Classifier(YAMNet) 추가
  - `send_cin("emotion", ...)` 대신 `sound`, `alert`, `stats` 세 컨테이너로 전송
- Minecraft 조작 코드는 이번 압축 파일에 들어 있지 않아 `minecraft/`에 mcpi 기반으로 새로 작성했다.
  수업의 Section 5 코드와 접속 방식(서버 주소, 포트, 플러그인)이 다르면 `mc_sound_twin.py`의 `Minecraft.create(...)` 줄만 맞추면 된다.

## Mobius에 저장되는 데이터

`/Mobius/SoundHome/sound` : 소리 이벤트가 확정될 때마다

```json
{"sound": "doorbell", "label": "초인종", "level": "important", "score": 0.82, "room": "entrance", "time": "2026-12-02 14:32:05"}
```

`/Mobius/SoundHome/alert` : 알림 상태가 바뀔 때마다 (`none` -> `active` -> `acked`)

```json
{"state": "active", "sound": "fire_alarm", "label": "화재경보", "level": "emergency", "level_ko": "긴급",
 "level_no": 3, "room": "all", "room_ko": "집 전체", "stage": 1, "time": "2026-12-02 14:35:10", "acked_time": null}
```

`/Mobius/SoundHome/stats` : 소리 종류별 누적 횟수와 미확인 알림 수

```json
{"counts": {"fire_alarm": 1, "doorbell": 3, "knock": 0, "...": 0}, "unacked": 1, "time": "2026-12-02 14:35:10"}
```

## 판단 조건 (device/alert_logic.py, device/sound_map.py)

| 등급 | 소리 (YAMNet 클래스) | 표시할 방 | 조건 |
| --- | --- | --- | --- |
| 긴급 | 화재경보 (Smoke detector, smoke alarm / Fire alarm), 유리 깨짐 (Shatter) | 집 전체 / 거실 | 신뢰도 0.4 이상 1회 |
| 중요 | 초인종 (Doorbell / Ding-dong), 노크 (Knock), 아기 울음, 전화벨 | 현관 / 침실 / 거실 | 최근 3회 분류 중 2회 이상 0.5 이상 |
| 생활 | 주전자 (Whistle / Steam whistle / Boiling), 전자레인지, 가전 알림음 (Beep, bleep), 물 틀어둠 | 주방 / 거실 | 중요와 같음 |

- 같은 소리는 10초 동안 다시 알리지 않는다.
- 높은 등급 알림이 떠 있는 동안 낮은 등급 소리는 기록(sound, stats)만 하고 화면 알림은 바꾸지 않는다.
- 긴급 알림이 30초 동안 확인되지 않으면 경보 단계(stage)를 1씩 올린다 (최대 3).
- YAMNet에는 `Kettle whistle` 클래스가 없어서 주전자는 `Whistle`, `Steam whistle`, `Boiling`으로 묶었다.
- 기준값은 실행 옵션 `--emergency-thr`, `--normal-thr`, `--cooldown`, `--escalate-after`로 바꿀 수 있다.

## 설치와 실행 순서

### 1. PC: Mobius 서버
수업에서 쓰는 Mobius를 실행한다 (기본 포트 7579). 리소스브라우저도 이 Mobius에 연결해 둔다.

### 2. 라즈베리파이: nCube-Thyme

```bash
cd nCube-Thyme
npm install
```

`conf.js`의 `cse.host`를 Mobius가 돌아가는 PC의 IP로 바꾸고 실행한다.

```bash
node thyme.js
```

`TCP Server (...) for TAS is listening on port 3105`가 보이면 AE와 컨테이너 생성이 끝난 것이다.
리소스브라우저에서 `Mobius > SoundHome > sound / alert / stats`가 생겼는지 확인한다.

### 3. 라즈베리파이: AIoT 디바이스

```bash
sudo apt install -y libportaudio2
cd device
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
./download_models.sh
python3 sound_alert.py
```

- 카메라 창에서 `q` 종료, `a` 수동 확인. 엄지를 1초 들면 알림이 확인 처리된다.
- 마이크 장치를 고르려면 `python3 -c "import sounddevice; print(sounddevice.query_devices())"`로 번호를 확인해 `--mic-device 번호`를 준다.
- 카메라 없이 쓰려면 `--no-camera` (콘솔에서 `ack` 입력으로 확인).
- 화면 좌우가 반대면 `--flip`.

### 4. PC: Minecraft 디지털 트윈

Minecraft 서버에 mcpi 호환 플러그인(예: RaspberryJuice, 포트 4711)이 있어야 한다.

```bash
cd minecraft
pip install -r requirements.txt
python3 mc_sound_twin.py --mobius http://127.0.0.1:7579 --build
```

- `--build`는 플레이어 옆에 집을 새로 짓고 좌표를 `house_origin.json`에 저장한다. 다음부터는 `--build` 없이 실행한다.
- 집 구조: 북서 현관, 북동 거실, 남서 주방, 남동 침실. 지붕은 유리라 위에서 내려다볼 수 있다.
- 표시: 긴급 빨강(집 전체면 모든 방, 지붕 테두리 깜빡임, 지붕 가운데 단계 블록), 중요 노랑, 생활 초록. 확인되면 꺼진다.
- 마당(집 남쪽)에 소리 종류별 누적 횟수를 기둥 높이로 쌓는다 (긴급 레드스톤, 중요 금, 생활 에메랄드).
- 채팅 한글이 깨지면 `--ascii-chat`.

### 5. PC: freeboard 대시보드 (선택)

1. `dashboard/sound_home_freeboard.json`의 `http://127.0.0.1:7579`를 Mobius 주소로 바꾼다 (PC에서 열면 그대로 둔다).
2. `freeboard/index.html`을 브라우저로 열고 `Load Freeboard`로 위 JSON을 불러온다.
3. 크롬이 로컬 네트워크 접근 허용을 물으면 허용한다. 브라우저가 Mobius 요청을 CORS로 막으면 Mobius의 CORS 설정을 확인한다.

## 데모 영상 촬영 순서

한 화면을 넷으로 나눠 라즈베리파이 카메라 창, Thyme(또는 Mobius) 로그, 리소스브라우저, Minecraft를 함께 띄우고 녹화한다.

1. 휴대폰이나 스피커로 초인종 소리를 재생한다 -> 카메라 창에 `ALERT: DOORBELL`, 리소스브라우저 `alert`의 최신 cin 갱신, Minecraft 현관 표시등 노랑과 채팅
2. 화재경보 소리를 재생한다 -> 집 전체 빨강, 지붕 깜빡임, 30초 뒤 단계 상향
3. 카메라 앞에서 엄지를 1초 든다 -> `acked`, Minecraft 표시등 소등
4. 마당 기둥과 freeboard의 누적 횟수가 늘어난 것을 보여 준다

실제 소리가 잘 안 잡힐 때 시연 보조용으로 `python3 sound_alert.py --simulate`(콘솔에 `doorbell`, `fire_alarm`, `ack` 입력)를 쓸 수 있다.
보고서와 영상에는 실제 마이크 입력으로 동작한 장면을 쓴다.

## 시험

```bash
cd device && python3 -m unittest test_alert_logic -v        # 판정 로직 단위 시험
python3 tools/mock_mobius.py                                 # Mobius 없이 연결 시험할 때만
python3 device/sound_alert.py --simulate --no-camera --dry-run
python3 minecraft/mc_sound_twin.py --dry-run --build
```

## 한계

- 마이크 한 대로는 소리가 난 방을 알 수 없어 소리 종류별로 미리 정한 방에 표시한다.
- TV나 영상 속 초인종 소리도 실제 소리로 인식할 수 있다.
- YAMNet 클래스에 없는 소리(가전 고유 멜로디 등)는 인식하지 못하며, 실제 인식률은 시연 환경에서 측정해야 한다.
- 음성은 저장하지 않고 분류 결과만 Mobius에 올린다.

## 참고

- MediaPipe Audio Classifier: https://ai.google.dev/edge/mediapipe/solutions/audio/audio_classifier
- MediaPipe Gesture Recognizer: https://ai.google.dev/edge/mediapipe/solutions/vision/gesture_recognizer
- nCube-Thyme-Nodejs, Mobius: https://github.com/IoTKETI
- freeboard: https://github.com/Freeboard/freeboard
