# 시험 도구 (실제 시연에는 쓰지 않는다)

| 파일 | 역할 |
| --- | --- |
| `run_e2e.py` | 전체 연동 시험. 실행 중인 Mobius 에 대해 nCube-Thyme, 디바이스, Minecraft 프로그램을 띄우고 결과를 확인한다 |
| `make_test_media.py` | 시험용 미디어를 `tests/media/`에 만든다 (제스처 영상, ESC-50 실제 녹음 2개) |
| `fake_mcpi_server.py` | RaspberryJuice 의 mcpi 통신 규약을 흉내 내는 서버. 실제 Minecraft 가 아니며, 명령 형식과 블록 읽기/쓰기만 확인한다 |
| `mock_mobius.py` | Mobius 가 없을 때 연결만 확인하는 최소 대역 서버 |
| `test_map.py` | 맵 파일 검증: 1.21.8 월드 파일의 블록, 표지판, 설정을 확인하고, `mc_sound_twin.py`가 RaspberryJuice 의 두 좌표 방식(ABSOLUTE, RELATIVE)에서 맵 좌표에 맞게 동작하는지 확인 |
| `measure_latency.py` | 알림 반영 지연 측정: 디바이스가 TAS 로 알림을 보낸 순간부터 Minecraft 표시등이 바뀔 때까지 (실행 중인 Mobius 와 맵을 연 서버 필요) |

## 맵 파일 시험

```bash
pip install -r minecraft/requirements-map.txt mcpi requests
python3 tests/test_map.py                              # 월드 파일 + 에뮬레이터 (두 좌표 방식)
python3 tests/test_map.py --real-mc 127.0.0.1:4711     # 맵을 연 실제 서버에서도
```

## 전체 연동 시험

한 PC 에서 세 환경을 모두 띄워 시험한다. `raspberrypi/device/venv`(requirements.txt 설치)와 Node.js 가 있어야 하고,
`run_e2e.py`를 실행하는 파이썬에는 `minecraft/requirements.txt`(mcpi, requests)가 설치되어 있어야 한다.

```bash
raspberrypi/device/venv/bin/python tests/make_test_media.py
python3 tests/run_e2e.py --mobius http://127.0.0.1:7579 --pi-python raspberrypi/device/venv/bin/python
```

실제 Minecraft 서버로 시험하려면 서버와 RaspberryJuice 를 켠 뒤 `--real-mc`를 붙인다 (집을 공중 (100, 64, 100)에 지으므로 시험용 월드에서 할 것).

시나리오

- A: 유리 깨지는 실제 녹음 + 엄지 척 영상 -> 거실 긴급 알림(빨강 깜빡임) -> 제스처로 확인 -> 소등
- B: 노크 실제 녹음 -> 현관 중요 알림(노랑), 누적 횟수가 디바이스 재시작 뒤에도 이어짐
- C: 화재경보를 확인하지 않음 -> 경보 단계 2, 3 으로 상향 (지붕 레드스톤 블록, 채팅) -> 콘솔 확인

로그는 `tests/media/e2e_logs/`에 남는다.

## 녹음 출처

ESC-50 (K. J. Piczak, "ESC: Dataset for Environmental Sound Classification," ACM MM 2015), CC BY-NC 3.0.
시험할 때 내려받기만 하고 저장소에는 넣지 않는다.
