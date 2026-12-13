# Sound Home: 소리 인식 기반 생활 알림 디지털 트윈 홈

청각장애인과 난청인, 그리고 노이즈캔슬링 이어폰을 낀 채 재택근무나 공부를 하는 사람은 초인종, 노크, 주전자, 화재경보 같은 생활 소리를 놓치기 쉽다.
이 프로젝트는 듣거나 말하지 않아도 되도록 모든 알림을 빛과 색, 글자로 보여 주고 손동작으로 확인하게 만든 생활 알림 디지털 트윈 홈이다.
라즈베리파이5의 마이크로 집 안 소리를 MediaPipe Audio Classifier(YAMNet)로 분류하고, 중요도에 따라 알림을 만들어 oneM2M 서버(Mobius)에 저장한 뒤, Minecraft 안의 집 모형(디지털 트윈)에 소리가 난 방을 표시한다.
사용자는 카메라 앞에서 엄지를 1초 이상 들어(MediaPipe Gesture Recognizer, Thumb_Up) 알림을 확인 처리한다.

- 데모 영상: https://youtu.be/npXBhMCNedc
- 보고서: [report/](report/) 폴더의 `(기말고사)한신스카이_논문보고서_202578219_김우용` (HWP, PDF)
- 개발 과정과 시행착오: [PROCESS.md](PROCESS.md)

```
 [라즈베리파이]                                  [노트북]                         [마인크래프트]
 USB 마이크 -> Audio Classifier(YAMNet) -+
                                         +-> 판정  Mobius (7579)                  minecraft/mc_sound_twin.py
 카메라 ----> Gesture Recognizer --------+    |    /Mobius/SoundHome/              |  Mobius 최신값(/la) 조회
                                              |      sound / alert / stats  <-----+
   device/sound_alert.py --TCP 3105--> nCube-Thyme --HTTP--> ^                     |  mcpi (4711)
                                                    리소스브라우저, freeboard       v
                                                          Spigot 1.21.8 서버 + RaspberryJuice 1.12.1
                                                                          (집 모형, 방별 표시등, 채팅)
```

## 폴더 구성: 실행하는 곳마다 하나씩

| 폴더 | 실행 위치 | 들어 있는 것 | 안내 |
| --- | --- | --- | --- |
| `raspberrypi/` | 라즈베리파이5 | `nCube-Thyme/` (oneM2M 디바이스 AE, TAS 중계), `device/` (소리, 제스처 인식과 알림 판정), `check_pi.py` | [raspberrypi/README.md](raspberrypi/README.md) |
| `laptop/` | 노트북 | `freeboard/` (대시보드), `dashboard/` (대시보드 설정), `check_laptop.py`. Mobius 서버와 리소스브라우저도 노트북에서 실행 | [laptop/README.md](laptop/README.md) |
| `minecraft/` | 노트북 (Minecraft 서버가 있는 곳) | `mc_sound_twin.py` (디지털 트윈), `house.py`, `mobius_client.py`, `check_minecraft.py`, 집이 미리 지어진 Minecraft 1.21.8 맵 `world_soundhome/`, 맵 데이터팩, 좌표 안내도 `map_guide.png` | [minecraft/README.md](minecraft/README.md) |
| `DEMO_SCRIPT.md` | 노트북 | 데모 영상 대본 (4분할 화면, 촬영 전 준비, 장면별 할 일과 내레이션) | [DEMO_SCRIPT.md](DEMO_SCRIPT.md) |
| `tests/` | 개발 PC | 전체 연동 시험과 시험용 대역 서버. 실제 시연에는 쓰지 않는다 | [tests/README.md](tests/README.md) |
| `remote/` | 노트북 | 노트북에서 SSH(Tailscale)로 라즈베리파이에 설치하고 실행하는 스크립트 | [remote/README.md](remote/README.md) |
| `demo_video/` | 노트북 | 촬영본으로 데모 영상을 만드는 편집 스크립트 (영상 파일은 용량 때문에 제외) | `make_demo.py` |
| `report/` | 노트북 (한글 설치) | 논문 보고서 HWP, PDF 와 만드는 스크립트 | [report/README.md](report/README.md) |

각 폴더는 그 폴더만 해당 기기에 복사해도 동작하도록 나눴다.
`minecraft/sound_map.py`는 `raspberrypi/device/sound_map.py`의 사본이므로 소리 매핑을 바꿀 때는 두 파일을 함께 고친다
(`minecraft/check_minecraft.py`가 두 파일이 같은지 검사한다).

## 실행 순서

1. 노트북: Mobius 서버 실행 -> `python3 laptop/check_laptop.py`
2. 라즈베리파이: `raspberrypi/nCube-Thyme`에서 `node thyme.js` -> `python3 raspberrypi/check_pi.py`
3. 라즈베리파이: `python3 raspberrypi/device/sound_alert.py`
4. 노트북: Spigot 1.21.8 서버(RaspberryJuice 1.12.1)에 맵 `minecraft/world_soundhome`을 넣고 접속 -> `python3 minecraft/check_minecraft.py` -> `python3 minecraft/mc_sound_twin.py`
5. 노트북: 리소스브라우저와 `laptop/freeboard/index.html`(대시보드 불러오기)

자세한 설치 방법은 각 폴더의 README를 따른다. 무엇을 어떻게 시험했는지는 [TEST_REPORT.md](TEST_REPORT.md)에 정리했다.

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

`/Mobius/SoundHome/stats` : 오늘의 소리 종류별 누적 횟수와 미확인 알림 수 (라즈베리파이를 다시 켜도 같은 날이면 이어서 센다)

```json
{"counts": {"fire_alarm": 1, "doorbell": 3, "knock": 0, "...": 0}, "unacked": 1, "time": "2026-12-02 14:35:10"}
```

## 판단 조건 (raspberrypi/device/alert_logic.py, sound_map.py)

| 등급 | 소리 (YAMNet 클래스) | 표시할 방 | 조건 |
| --- | --- | --- | --- |
| 긴급 | 화재경보 (Smoke detector, smoke alarm / Fire alarm), 유리 깨짐 (Shatter) | 집 전체 / 거실 | 신뢰도 0.4 이상 1회 |
| 긴급 | 화재경보 (Alarm) | 집 전체 | 최근 5회 중 4회 이상 0.25 이상 (이어질 때만) |
| 중요 | 초인종 (Doorbell / Ding-dong), 노크 (Knock), 아기 울음, 전화벨 | 현관 / 침실 / 거실 | 최근 3회 중 2회 이상 0.5 이상, 또는 1회라도 0.7 이상 |
| 생활 | 주전자 (Whistle / Steam whistle / Boiling), 전자레인지, 가전 알림음 (Beep, bleep), 물 틀어둠 | 주방 / 거실 | 중요와 같음 |

- 같은 소리는 10초 동안 다시 알리지 않는다.
- 높은 등급 알림이 떠 있는 동안 낮은 등급 소리는 기록(sound, stats)만 하고 화면 알림은 바꾸지 않는다.
- 긴급 알림이 30초 동안 확인되지 않으면 경보 단계(stage)를 1씩 올린다 (최대 3).
- 노크처럼 1초 안에 끝나는 소리는 3회 중 2회 조건을 채우기 어려워서, 1회 0.7 이상이면 바로 알리는 조건을 더했다 (실제 녹음 시험 결과 반영).
- 벨이 계속 울리는 화재경보는 실기기 녹음에서 `Smoke detector`가 아니라 `Alarm`, `Telephone`, `Ringtone`으로 분류되었다.
  그래서 `Alarm`을 화재경보에 넣되, 초인종 사이나 전화벨에 한 번씩 섞여 나오는 `Alarm`을 거르려고 여러 번 이어질 때만 인정한다
  (`--sustain-thr`, `--sustain-need`). 전화벨이 5초 넘게 계속 울리면 화재경보로 잘못 알릴 수 있다.
- YAMNet에는 `Kettle whistle` 클래스가 없어서 주전자는 `Whistle`, `Steam whistle`, `Boiling`으로 묶었다.
- 기준값은 `sound_alert.py`의 `--emergency-thr`, `--normal-thr`, `--strong-thr`, `--cooldown`, `--escalate-after`로 바꿀 수 있다.

## 기반 코드에서 바꾼 점

- `raspberrypi/nCube-Thyme/conf.js`: 예제 AE `SOPHIE_DEMO`(appid `measure_co2`)를 `SoundHome`(appid `sound_home`)으로, 컨테이너 `tvoc, co2, temp`를 `sound, alert, stats`로 바꾸고 구독을 비웠다.
- `raspberrypi/nCube-Thyme/http_adn.js`: `Content-Length`를 글자 수(`bodyString.length`)에서 바이트 수(`Buffer.byteLength`)로 고쳤다.
  원본 방식으로 한글이 든 cin 을 보내면 Mobius 가 `400 Bad Request`로 거절한다 (실제 Mobius 3.1.3에서 확인).
- `raspberrypi/device/facial_recognition_original.py`(참고용 원본) -> `sound_alert.py`: TAS 소켓 전송(`send_cin`), 카메라 루프, 화면 표시 구조는 유지하고
  표정 분류를 Gesture Recognizer로, 마이크와 Audio Classifier를 추가했다.
- `laptop/freeboard/`: 수정하지 않았다. 대시보드 설정 `laptop/dashboard/sound_home_freeboard.json`만 새로 만들었다.
- Minecraft 조작 코드는 받은 압축 파일에 없어 `minecraft/`에 mcpi 기반으로 새로 작성했다.

## 한계

- 마이크 한 대로는 소리가 난 방을 알 수 없어 소리 종류별로 미리 정한 방에 표시한다.
- 실제 녹음 시험에서 아기 울음은 3개 중 0개를 알렸고(YAMNet이 말소리, 웃음으로 분류), 알람시계 소리 3개 중 2개가 전화벨로 잘못 알려졌다.
- TV나 영상 속 초인종 소리도 실제 소리로 인식할 수 있다.
- 데모에 쓴 헤드셋(G733) 마이크로는 화재경보 소리(벨형, 삑소리형)가 화재경보로 인식되지 않아, 데모 영상의 화재경보 장면은
  `--inject` 시뮬레이션 입력으로 만들었다. 초인종 인식과 엄지 척 확인은 실제 마이크와 카메라로 동작한다.
- 음성은 저장하지 않고 분류 결과만 Mobius에 올린다.
