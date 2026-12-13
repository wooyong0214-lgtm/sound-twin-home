# 노트북에서 라즈베리파이 원격 조종 (SSH)

노트북의 Claude Code 가 라즈베리파이의 설치, 점검, 실행까지 맡을 수 있도록 SSH 키 접속을 쓴다.
키를 한 번 등록하면 노트북에서 `ssh soundpi "명령"`으로 비밀번호 없이 파이 명령을 실행한다.
파이의 프로그램은 tmux 안에서 돌리므로 SSH 연결이 끊겨도 계속 동작하고, 출력은 노트북에서 언제든 다시 읽을 수 있다.

| 파일 | 실행 위치 | 역할 |
| --- | --- | --- |
| `find_pi.ps1` | 노트북 | 같은 네트워크에서 라즈베리파이(MAC 앞자리)와 SSH 포트를 찾음, `-Save`로 접속 설정 저장 |
| `install_key.ps1` | 노트북 | 공개키를 파이에 등록 (파이 비밀번호를 사람이 한 번 입력) |
| `ssh_config.ps1` | 노트북 | `~/.ssh/config`에 접속 이름 `soundpi` 기록 |
| `sync_to_pi.ps1` | 노트북 | 저장소의 `raspberrypi/`와 이 폴더의 파이용 스크립트를 파이의 `~/sound-twin-home`으로 보냄 |
| `pi_setup.sh` | 파이 | 패키지, npm, venv, mediapipe, 모델, 단위 시험, Thyme 의 Mobius 주소 설정 (선택: VNC) |
| `pi_run.sh` | 파이 | Thyme, 디바이스를 tmux 로 켜고 끄기, 출력 보기, 콘솔 입력 보내기 |

노트북 키: `~/.ssh/id_ed25519_soundpi` (2026-12-13 생성, 비밀번호 없음. Claude 가 사람 입력 없이 쓰기 위한 것이므로 이 노트북 밖으로 복사하지 않는다).

## 1. 네트워크

파이와 노트북이 서로 통신할 수 있어야 한다 (파이 -> 노트북 Mobius 7579, 노트북 -> 파이 SSH 22).
건물 공용 와이파이는 기기끼리 통신을 막는 경우가 많아서 (2026-12-13 에 쓰던 AP-6-1301-5G 에서는 공유기 말고 다른 기기가 보이지 않았다) 아래 방법을 권한다.

- 지금 쓰는 방법: Tailscale. 노트북과 파이가 같은 와이파이(기기끼리 통신이 막혀 있어도)나 서로 다른 네트워크에 있어도 `100.x` 주소로 서로 닿는다.
  노트북에는 설치했고(2026-12-13, winget `Tailscale.Tailscale` 1.106.4), 파이 쪽 순서는 [PI_TAILSCALE.md](PI_TAILSCALE.md).
  이 경우 아래 2 의 `find_pi.ps1`은 쓰지 않고, 노트북의 `tailscale status`에 나오는 파이 주소로 `install_key.ps1`을 실행한다.
- 다른 방법: 노트북의 Windows 모바일 핫스폿(설정 -> 네트워크 및 인터넷 -> 모바일 핫스폿)을 켜고 파이를 거기에 붙인다.
  노트북 주소가 `192.168.137.1`로 고정되므로 Thyme 의 Mobius 주소도 이 값으로 정해진다.
- 휴대폰 핫스폿에 둘 다 붙여도 된다 (이때는 노트북 IP 를 `ipconfig`로 확인).
- 파이가 노트북의 Mobius 에 붙으려면 Windows 방화벽에서 TCP 7579(필요하면 1883) 인바운드를 허용해야 한다.

## 2. 파이 준비 (둘 중 하나)

A. SD 카드를 새로 굽는 경우 (비밀번호 입력이 아예 필요 없음)

Raspberry Pi Imager -> OS 사용자 지정에서
사용자 이름, 와이파이(노트북 핫스폿 이름과 비밀번호), SSH 사용 -> "공개 키 인증만 허용"을 고르고 아래 공개키를 붙여 넣는다.

```
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMRN0lLOtXX4PsdMvgxSfthuOil6bugzix7A1rzY77j soundhome-laptop
```

B. 이미 쓰던 파이인 경우

파이에서 SSH 를 켜고(`sudo raspi-config nonint do_ssh 0`) 노트북과 같은 네트워크에 붙인 뒤, 노트북에서 키를 한 번 등록한다.

```powershell
powershell -ExecutionPolicy Bypass -File remote\find_pi.ps1
powershell -ExecutionPolicy Bypass -File remote\install_key.ps1 -HostName <파이 IP> -User <파이 사용자 이름>
```

A 로 준비했다면 `find_pi.ps1 -User <사용자 이름> -Save`만 실행하면 된다.

## 3. 설치와 실행 (여기부터는 Claude Code 가 노트북에서 대신 실행할 수 있다)

```powershell
ssh soundpi "hostname; uname -m; python3 --version"
powershell -ExecutionPolicy Bypass -File remote\sync_to_pi.ps1
ssh soundpi "~/sound-twin-home/remote/pi_setup.sh 192.168.137.1"
ssh soundpi "~/sound-twin-home/remote/pi_run.sh start thyme"
ssh soundpi "~/sound-twin-home/remote/pi_run.sh check"
ssh soundpi "~/sound-twin-home/remote/pi_run.sh start device"
ssh soundpi "~/sound-twin-home/remote/pi_run.sh log device"
ssh soundpi "~/sound-twin-home/remote/pi_run.sh stop all"
```

- `pi_setup.sh`의 첫 단계는 `sudo`를 쓴다. Imager 로 만든 첫 사용자는 비밀번호 없이 sudo 가 되지만, 비밀번호를 묻는 설정이면 안내 문구를 내고 멈추므로 그 줄만 파이에서 직접 실행한다.
- 카메라 창은 파이 데스크톱에 뜬다. 데모 화면에 넣으려면 파이에 모니터를 연결하거나 `pi_setup.sh 192.168.137.1 --vnc`로 VNC 를 켜고 노트북의 VNC 뷰어로 파이 화면을 띄운다.
- 데모 실행: `pi_run.sh start device --mic-device 1 --inject --reset-stats`. 초인종은 실제 마이크로 인식하고,
  화재경보는 `pi_run.sh send device fire_alarm`으로 시뮬레이션한다 (G733 헤드셋 마이크로는 화재경보 소리가 인식되지 않음, TEST_REPORT 참고).
  확인은 카메라 엄지 척, 또는 `pi_run.sh send device ack`.
- 리소스브라우저(resBrowser-desktop, oneM2M Resource Monitor for Mobius): 주소 `http://127.0.0.1:7579`,
  Target Resource `/Mobius/SoundHome`, 1 Latest 를 고르고 START 를 누른다 (동그란 버튼이 안 먹으면 아래 START 글자를 누름).
  alert, sound, stats 오른쪽 화살표를 눌러 펼쳐 두면 새 데이터가 올 때마다 빨간 글씨로 바뀐다.
  처음 펼칠 때는 예전 값이 보일 수 있으니, 촬영 전에 시험 이벤트를 하나 보내 세 곳을 최신으로 맞춘다.
- 시연 보조: `pi_run.sh start device --simulate`는 마이크를 끄고 콘솔 입력만 쓴다.
- `sound_probe.py`: 시연 소리를 녹음해 YAMNet 클래스를 시간 순으로 본다 (`rec`, `score`).
- 실시간으로 보고 싶을 때는 노트북 터미널에서 `ssh -t soundpi "tmux attach -t device"` (빠져나올 때 `Ctrl-b` 다음 `d`).
