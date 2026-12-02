# 검증 보고서

검증일 2026-12-02. 개발 PC(Linux x86_64) 한 대에서 세 환경을 모두 띄워 시험했다.

## 시험 환경

| 구분 | 사용한 것 |
| --- | --- |
| 라즈베리파이 쪽 파이썬 | Python 3.11.18 (Raspberry Pi OS Bookworm 과 같은 버전), Python 3.13.18 (Trixie 와 같은 버전) |
| 라즈베리파이 쪽 패키지 | `requirements.txt` 그대로 설치: mediapipe 1.2.3, numpy 2.4.6 / 2.5.5, opencv-contrib-python 5.1.0, sounddevice 0.5.6 |
| nCube-Thyme | 제공된 2.3.3, Node.js 22.23.5 |
| Mobius | IoTKETI Mobius 3.1.3 (GitHub 최신), MySQL 백엔드 (MariaDB 10.11) |
| Minecraft 쪽 파이썬 | Python 3.12, `minecraft/requirements.txt` 그대로 설치: mcpi 1.2.1, requests 2.34.2 |
| Minecraft 서버 | 실제 서버 대신 `tests/fake_mcpi_server.py` (RaspberryJuice 통신 규약 에뮬레이터). 아래 "시험하지 못한 것" 참고 |
| 브라우저 | Chromium (freeboard 대시보드 표시 확인) |
| 소리 | ESC-50 데이터셋의 실제 녹음 15개 (노크, 아기 울음, 유리 깨짐, 알람시계, 사이렌 각 3개) |
| 제스처 | MediaPipe 예제 손 사진(Victory, Thumb_Up)으로 만든 6초 영상 |

## 결과 요약

| 시험 | 결과 |
| --- | --- |
| 문법 검사: 모든 .py (3.11, 3.13), conf.js, http_adn.js, 대시보드 JSON, download_models.sh | 통과 |
| 판정 로직 단위 시험 12개 (3.11, 3.13) | 12/12 통과 |
| `raspberrypi/check_pi.py` (Thyme 실행 중, 카메라와 마이크 제외) | 3.11, 3.13 모두 PASS 6, FAIL 0 |
| `laptop/check_laptop.py` (실제 Mobius) | PASS 7, FAIL 0 (CORS preflight 포함) |
| `minecraft/check_minecraft.py` (에뮬레이터 + 실제 Mobius) | PASS 7, FAIL 0. 플레이어 없음 상황은 WARN 1 로 정상 안내 |
| `tests/run_e2e.py` 실제 Mobius, 라즈베리파이 파이썬 3.11 | 18/18 통과 |
| `tests/run_e2e.py` 실제 Mobius, 라즈베리파이 파이썬 3.13 | 18/18 통과 |
| `tests/run_e2e.py` 시험용 Mobius 대역(`mock_mobius.py`) | 18/18 통과 |
| freeboard 대시보드 (실제 Mobius, 알림 중 / 확인됨 두 상태) | 모든 위젯 값 표시 확인 |

전체 연동 시험(`run_e2e.py`)에서 확인한 내용

- A: 유리 깨지는 실제 녹음 -> 디바이스가 Shatter 로 인식 -> Thyme -> Mobius `alert` active -> Minecraft 거실 표시등 빨강 깜빡임(관측 순서 흰-빨-흰-빨...) -> 엄지 척 영상 1초 유지 -> `acked` -> 소등, 마당 레드스톤 기둥
- B: 노크 실제 녹음(점수 0.738) -> 현관 노랑, 다른 방 꺼짐, 마당 금 기둥, 디바이스를 다시 켜도 오늘 누적 횟수 유지
- C: 화재경보를 확인하지 않음 -> 경보 단계 1 -> 2 -> 3 (Mobius, 지붕 레드스톤 3칸, 채팅) -> 콘솔 확인 -> 정리
- 채팅 기록: `[거실] 유리 깨짐 감지`, `알림 확인됨`, `[현관] 노크 감지`, `!! 2단계 경보: 화재경보 ...`

## 실제 녹음 인식 결과 (ESC-50, `sound_alert.py --wav`)

| 녹음 | 알림 | 비고 |
| --- | --- | --- |
| 노크 3개 | 노크 2개 | 나머지 1개는 Knock 0.59 한 번만 잡혀 조건 미달 |
| 유리 깨짐 3개 | 유리 깨짐 2개 | 나머지 1개는 Cap gun, Gunshot 으로 분류 |
| 아기 울음 3개 | 0개 | YAMNet 이 Speech, Laughter, Goat 로 분류 |
| 알람시계 3개 | 전화벨 2개 (오알림) | Telephone bell ringing 점수가 높게 나옴 |
| 사이렌 3개 | 0개 | 집 밖 사이렌은 알리지 않는 것이 의도한 동작 |

화재경보와 초인종은 이 환경에서 쓸 수 있는 실제 녹음이 없어 확인하지 못했다.
합성한 경보음은 `Smoke detector`가 아니라 `Alarm`, `Buzzer`, `Beep`로 분류되었으므로,
시연에 쓸 소리를 라즈베리파이에서 재생해 콘솔의 `[AUDIO]` 출력으로 어떤 클래스가 나오는지 먼저 확인해야 한다.

## 검증 중 발견해 고친 문제

| 문제 | 확인 방법 | 조치 |
| --- | --- | --- |
| nCube-Thyme 이 한글이 든 cin 을 보내면 실패 | 원본 방식(글자 수 Content-Length)으로 실제 Mobius 에 보내면 `400 Bad Request`, 바이트 수로 보내면 `201 Created` | `http_adn.js`에서 `Buffer.byteLength` 사용 |
| mediapipe 0.10.14 + numpy 2 조합이면 모델을 불러올 때 프로그램이 죽음 (Segmentation fault) | Python 3.11 에서 재현, numpy 1.26 으로 바꾸면 정상 | `requirements.txt`를 시험한 `mediapipe>=1.2,<2`로 고정 |
| `opencv-python`과 mediapipe 가 설치하는 `opencv-contrib-python`이 겹쳐 `cv2`가 두 번 설치됨 | 설치 목록 확인 | `requirements.txt`에서 `opencv-python` 제거 |
| 1초 안에 끝나는 노크를 놓침 (3개 중 1개만 알림) | 실제 녹음 시험 | 1회 0.7 이상이면 바로 알리는 조건 추가 -> 3개 중 2개 |
| 디바이스를 다시 켜면 누적 횟수가 0 으로 돌아감 | 연동 시험 설계 중 발견 | 오늘 날짜의 횟수를 `device/stats_today.json`에 저장하고 이어서 셈 |
| freeboard 에서 미확인 알림 수 0 이 빈칸으로 보임 | 대시보드 화면 확인. freeboard 가 빈 문자열과 0 을 같다고 보고 건너뜀 | 해당 위젯의 숫자 애니메이션을 끔 (freeboard 코드는 그대로) |
| 플레이어가 접속하지 않은 상태에서 `--build`하면 오류로 멈춤 | 에뮬레이터의 플레이어 없음 모드 | 안내 문구를 내고 종료하도록 수정 |
| 폴더를 옮긴 뒤 `.gitignore`가 모델 파일(12MB)을 걸러내지 못함 | `git check-ignore` | 경로 수정 |

## 시험하지 못한 것

- 실제 Minecraft 서버: 이 개발 환경에서 서버 프로그램(Paper, RaspberryJuice) 내려받기가 허용되지 않아,
  RaspberryJuice 와 같은 통신 규약을 쓰는 에뮬레이터로 mcpi 명령과 블록 읽기/쓰기를 확인했다.
  실제 서버에서는 `minecraft/check_minecraft.py`와 `tests/run_e2e.py --real-mc`로 확인한다.
- 라즈베리파이 실기기: ARM 보드, USB 마이크, 카메라로는 돌려 보지 못했다. 같은 파이썬과 mediapipe 버전을 x86 에서 시험했고,
  mediapipe 1.2.3 에 라즈베리파이용(manylinux_2_28_aarch64) 패키지가 있는 것은 확인했다. 실기기에서는 `raspberrypi/check_pi.py`로 확인한다.
- Windows 노트북: 노트북과 Minecraft 쪽 코드는 파이썬 표준 기능과 mcpi, requests 만 쓰지만 Windows 에서 실행해 보지는 않았다.
- 수업에서 쓰는 Mobius 버전과 리소스브라우저: Mobius 3.1.3 으로 시험했다. 이전 2.x 버전과 리소스브라우저는 시험하지 않았다.
  시험용 DB 는 MariaDB 라서 Mobius 의 MySQL 8 전용 정렬 규칙(utf8mb4_0900_ai_ci) 3곳을 MariaDB 용으로 바꿔 넣었다 (시험 환경에만 해당).
- `device/facial_recognition_original.py`: 비교용 원본이라 실행하지 않았다.
