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
| Minecraft 서버 | Paper 1.21.8 (빌드 60, Spigot 1.21.8 과 같은 월드 형식) + RaspberryJuice 1.12.1, Java 21. RELATIVE, ABSOLUTE 두 좌표 방식. 보조로 `tests/fake_mcpi_server.py` (통신 규약 에뮬레이터) |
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

## Minecraft 1.21.8 (2026-12-07 추가)

대상 서버를 Spigot 1.21.8 + RaspberryJuice 1.12.1 로 정하고, 같은 버전의 Paper 1.21.8 서버를 이 개발 환경에서 실제로 띄워 시험했다.

| 확인 | 결과 |
| --- | --- |
| RaspberryJuice 1.12.1 이 1.21.8 에서 켜지는지 | 옛 플러그인 지원으로 켜짐 (`api-version` 경고만 나옴) |
| 프로그램이 쓰는 옛 블록 번호 15종 (양털 6색, 석재 벽돌, 판자, 유리, 발광석, 금, 에메랄드, 레드스톤 블록, 잔디, 표지판) | 놓고 다시 읽은 값이 모두 같음 |
| 채팅 한글 | 서버 기록에 그대로 나옴 (Java 21 기본 문자 코드가 UTF-8) |
| 맵 만들기 | 데이터팩 `soundhome:build`를 실제 서버에서 실행해 지은 월드를 그대로 맵으로 씀 |
| 맵 파일 (`tests/test_map.py`) | DataVersion 4440, 스폰 (40, -49, 22), 평지, 게임 규칙, 데이터팩, 8,757칸과 표지판 15개 모두 일치 |
| 좌표 방식 자동 판별 | RELATIVE 에서는 (-8, -11, 10), ABSOLUTE 에서는 (32, -60, 32)를 스스로 찾음 (실제 서버, 에뮬레이터 모두) |
| 실제 서버에서 맵 시나리오 | 초인종 -> 현관 (36, -60, 36) 노랑, 화재경보 2단계 -> 네 방 빨강 깜빡임과 지붕 레드스톤 2칸, 확인 뒤 기둥 말고는 원래대로. RELATIVE, ABSOLUTE 각각 24/24 통과 |
| 실제 서버 + 실제 Mobius 전체 연동 (`run_e2e.py --real-mc`) | 17/17 통과 (유리 깨짐 녹음 + 엄지 척, 노크 녹음, 화재경보 단계 상향) |
| 알림 반영 지연 (`tests/measure_latency.py`, 10회) | 알림 표시 평균 0.47초 (최소 0.09, 최대 0.55), 확인 처리 평균 0.51초. 대부분이 디지털 트윈 프로그램의 조회 주기 0.5초 |

발견해 고친 문제

| 문제 | 조치 |
| --- | --- |
| RaspberryJuice 는 기본 설정(`location: RELATIVE`)에서 좌표를 월드 스폰 기준으로 받는다. 앞서 만든 1.12 맵은 화면 좌표 그대로 쓴다고 가정해 이 설정에서는 집과 표시등 자리가 어긋났다 | 맵의 벽, 바닥, 지붕 블록을 두 자리에서 찾아 좌표 방식을 스스로 판별 (`house.locate_map`) |
| 1.21 평지는 땅이 Y=-61 로 내려가 집 기준점이 바뀜 | 맵 기준점 (32, -60, 32), 스폰 (40, -49, 22) |
| 1.12 형식으로 직접 쓴 맵은 1.21.8 에서 바로 쓸 수 없음 | 1.21.8 서버가 데이터팩으로 지은 월드로 교체, 직접 쓰던 `make_map.py` 삭제 |
| 평지 설정 없이 서버를 처음 켜면 `No key layers` 오류 | 맵을 만들 때 `generator-settings`에 층 구성을 넣음 (배포하는 맵에는 이미 들어 있음) |

참고: 바닥 판자 아래 잔디 23칸은 빛을 못 받아 Minecraft 가 흙으로 바꿨다. 게임의 정상 동작이며 시험에서 같은 것으로 본다.

## Spigot 1.21.8 과 Windows (2026-12-13 추가)

데모에 쓸 노트북(Windows 11, Python 3.13.2, Java 25)에서 Spigot 1.21.8(CraftBukkit 4534-Spigot-7c52c66-65f1f11)과 RaspberryJuice 1.12.1 로 시험했다.

| 시험 | 결과 |
| --- | --- |
| 맵 `world_soundhome` 열기 | 정상. RaspberryJuice 가 RELATIVE 방식, 포트 4711 로 켜짐 |
| `minecraft/check_minecraft.py --skip-mobius` (플레이어 미접속) | PASS 6, WARN 1(플레이어 없음), FAIL 0. 좌표 방식 RELATIVE, 집 기준점 (-8, -11, 10) 을 찾음 |
| `tests/test_map.py --real-mc 127.0.0.1:4711` | 24/24 통과 (에뮬레이터 두 좌표 방식 + 실제 Spigot) |
| 채팅 한글 | Spigot 서버 기록에 `[현관] 초인종 감지 ...` 그대로 나옴 |

시험 뒤 서버 폴더의 맵은 깨끗한 사본으로 다시 바꿔 두었다 (시험이 마당 기둥을 남기기 때문).

Windows 에서 발견해 고친 문제

| 문제 | 조치 |
| --- | --- |
| `tests/fake_mcpi_server.py`가 클라이언트 연결이 끊길 때마다 `ConnectionResetError` 기록을 찍음 (Windows 는 끊긴 연결을 EOF 대신 예외로 알림). 시험 결과에는 영향 없음 | 해당 예외를 조용히 넘기도록 수정 |
| PowerShell 에서 `java -Dfile.encoding=UTF-8 ...`로 서버를 켜면 옵션이 쪼개져 실행 실패 | 서버 폴더에 `start_server.bat`을 두고, 안내에 따옴표로 감싼 명령을 적음 |

## 라즈베리파이5 실기기 (2026-12-13 추가)

Raspberry Pi 5 Model B (8GB, Raspberry Pi OS Trixie = Debian 13, aarch64, Python 3.13.5, Node.js 24.21.0) 에 노트북에서 SSH(Tailscale)로 설치하고 점검했다. 방법은 [remote/README.md](remote/README.md).

| 시험 | 결과 |
| --- | --- |
| `remote/pi_setup.sh` (패키지, npm install, venv, 모델) | 정상. mediapipe 1.4.0, numpy 2.5.5, opencv 5.1.0 이 설치됨 (시험했던 1.2.3 보다 새 버전, `requirements.txt` 범위 안) |
| 판정 로직 단위 시험 | 12/12 통과 |
| `raspberrypi/check_pi.py` | PASS 5 (파이썬, 패키지, 모델 로드와 추론, PortAudio, conf.js). 마이크, 카메라는 연결하지 않아 FAIL, Mobius 는 노트북에서 켜지 않아 FAIL, Thyme 미실행 WARN |

수업용 Mobius 2.4.36(노트북 Windows, MySQL 8.0) 과 실기기 연동

| 시험 | 결과 |
| --- | --- |
| 파이 -> 노트북 Mobius (Tailscale 100.x, 와이파이 172.16.11.x 두 경로) | 둘 다 CSEBase 응답. 노트북 방화벽의 기존 개인 네트워크 규칙으로 충분했음 |
| 파이에서 nCube-Thyme 실행 | AE `SoundHome`, 컨테이너 `sound, alert, stats` 생성, TAS 3105 대기 |
| `raspberrypi/check_pi.py --skip-camera --skip-mic` | PASS 6, FAIL 0 |
| `laptop/check_laptop.py` (Mobius 2.4.36) | PASS 7, FAIL 0 (CORS preflight 포함) |
| 파이 `sound_alert.py --simulate` 로 초인종 -> 확인 | Mobius `alert` cin 저장(한글 포함), Spigot 맵의 현관 표시등 노랑과 초인종 기둥 금 블록 -> 확인 뒤 소등 |

| 실제 USB 웹캠(Microdia 0c45:64ab) + 엄지 척 | 초인종 알림 중 카메라 앞 엄지 척 -> `[GESTURE] Thumb_Up -> 알림 확인`, Mobius `acked`, Minecraft 현관 소등 |
| `check_pi.py` 전체 (마이크 G733 헤드셋, 웹캠 연결) | PASS 9, FAIL 0 (마이크 녹음 크기가 매우 작다는 안내) |
| 실제 마이크 소리 분류 | 헤드셋 마이크가 말소리(Speech 0.94), 타자 소리는 잡지만 방 안의 노크 소리는 분류되지 않음. 헤드셋 마이크는 입 가까운 소리용이라 소리가 작게 들어옴 |
| 휴대폰으로 튼 초인종 영상 (마이크 앞, `remote/sound_probe.py`로 0.5초 단위 분석) | Doorbell 최고 0.98, Ding-dong 0.96. 같은 녹음을 `sound_alert.py --wav --dry-run`에 넣으면 초인종 알림 1건. 처음 시험에서는 멀리서 틀어 Telephone bell ringing 0.80 으로 잡혀 전화벨 알림이 났음 |
| 휴대폰으로 튼 화재경보 영상 (벨이 계속 울리는 형태) | Smoke detector, Fire alarm 클래스는 한 번도 나오지 않음. Telephone 최고 0.94, Ringtone 0.85, Alarm 0.80 으로 분류되어 화재경보 알림이 나지 않음 |
| 조치 뒤 같은 녹음 재생 (`Alarm`을 이어질 때만 화재경보로 인정, 분류 결과 상위 10개 사용) | 초인종 구간: 초인종 알림만 (Alarm 이 섞여도 화재경보 없음). 화재경보 구간: 긴급 화재경보 알림. 전화벨 오알림 없음. 단위 시험 14개(2개 추가) 통과 |
| 같은 벨형 화재경보를 실제 마이크로 10초 | 첫 울림만 Telephone 0.97, Alarm 0.89 로 잡혀 전화벨 알림. 이후 Alarm 은 0.33, 0.41 로 띄엄띄엄 나와 화재경보 조건 미달 |
| 삑소리형 연기 감지기 영상을 실제 마이크로 10초 | Whale vocalization 0.80, Music 0.67, Flute, Cat 으로 분류. Smoke detector 는 나오지 않음 (Alarm 최고 0.15) |

| 리소스브라우저 (resBrowser-desktop, `/Mobius/SoundHome`) | AE 아래 alert, sound, stats 컨테이너와 구독이 트리로 보이고, 새 cin 이 오면 실시간으로 바뀜. 처음에는 sound, stats 갱신을 놓치는 경우가 있어, TAS 전송 사이에 0.15초 간격을 넣은 뒤 연속 두 번 세 곳 모두 갱신 확인 |
| 데모 모드 `--inject` (실제 마이크 + 화재경보 시뮬레이션) | `send device fire_alarm` -> 긴급 알림, 방 빨강 깜빡임, 지붕 1단계 -> 30초 뒤 Mobius stage 2, 지붕 레드스톤 2칸, 채팅 `!! 2단계 경보` -> 확인 처리 |

헤드셋(G733) 마이크는 사람 목소리용이라 일정한 전자음이 약하게 또는 다르게 들어오는 것으로 추정한다. 생활 소리 인식에는 무지향성 USB 마이크가 맞다.

시험 뒤 `--reset-stats`로 오늘 누적 횟수를 0 으로 돌려 맵 기둥도 비웠다.

발견해 고친 문제: 파이의 Node.js 가 NodeSource 판이면 데비안 `npm` 패키지와 충돌하므로 `pi_setup.sh`는 node 가 없을 때만 `nodejs npm`을 설치한다.

## 시험하지 못한 것

- Spigot 1.21.8 에 Minecraft 클라이언트로 접속한 상태: 플레이어가 필요한 점검(플레이어 위치)과 게임 화면은 데모 촬영 때 확인한다.
- 게임 화면: 클라이언트로 접속해 눈으로 보지는 못했다. 블록은 RaspberryJuice 와 월드 파일로 읽어 확인했고, 채팅은 서버 기록으로 확인했다.
- 라즈베리파이 실기기의 마이크와 카메라: 보드와 소프트웨어는 위 표처럼 확인했고, USB 마이크와 카메라는 아직 연결해 시험하지 못했다. 아래는 실기기 시험 전에 적은 내용이다.
  ARM 보드, USB 마이크, 카메라로는 돌려 보지 못했다. 같은 파이썬과 mediapipe 버전을 x86 에서 시험했고,
  mediapipe 1.2.3 에 라즈베리파이용(manylinux_2_28_aarch64) 패키지가 있는 것은 확인했다. 실기기에서는 `raspberrypi/check_pi.py`로 확인한다.
- Windows 노트북: Minecraft 쪽은 위 표처럼 확인했다. `laptop/check_laptop.py`와 이 노트북의 Mobius 2.4.36 은 아직 돌려 보지 않았다.
- 리소스브라우저: 수업용 Mobius 2.4.36 연동은 위 표처럼 확인했고, 리소스브라우저 화면은 아직 띄워 보지 않았다.
  시험용 DB 는 MariaDB 라서 Mobius 의 MySQL 8 전용 정렬 규칙(utf8mb4_0900_ai_ci) 3곳을 MariaDB 용으로 바꿔 넣었다 (시험 환경에만 해당).
- `device/facial_recognition_original.py`: 비교용 원본이라 실행하지 않았다.
