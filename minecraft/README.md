# 마인크래프트 환경 (디지털 트윈)

Mobius 의 `alert`, `stats` 최신값을 읽어 Minecraft 안의 집 모형에 반영한다.
Minecraft 서버가 있는 노트북에서 이 폴더(`minecraft/`)만 있으면 실행된다.

| 파일 | 역할 |
| --- | --- |
| `mc_sound_twin.py` | 실행 파일. Mobius 조회 -> 표시등, 채팅, 누적 기둥 반영 |
| `house.py` | 집 모형 짓기와 블록 배치 (방 좌표, 표시등, 경보 단계, 마당 기둥) |
| `mobius_client.py` | Mobius 최신 cin(`/la`) 조회 |
| `sound_map.py` | `raspberrypi/device/sound_map.py`의 사본 (두 파일을 함께 고칠 것) |
| `check_minecraft.py` | 이 환경 점검 스크립트 |

## 준비

- Minecraft Java 서버(Spigot 또는 Paper)와 mcpi 호환 플러그인 RaspberryJuice (기본 포트 4711).
  수업의 Section 5 실습과 같은 서버를 쓰면 된다.
- 파이썬 패키지:

```bash
pip install -r minecraft/requirements.txt
```

## 점검

게임에 접속한 상태에서 실행한다.

```bash
python3 minecraft/check_minecraft.py --mc-host 127.0.0.1 --mobius http://127.0.0.1:7579
```

포트 접속, 채팅, 블록 쓰기/읽기(플레이어 머리 위 20칸에 양털을 놓았다가 되돌림), 플레이어 위치, Mobius 조회, 매핑표 사본 일치를 확인한다.

## 실행

```bash
cd minecraft
python3 mc_sound_twin.py --mobius http://127.0.0.1:7579 --build
```

- `--build`는 플레이어 옆에 집을 새로 짓고 좌표를 `house_origin.json`에 저장한다. 다음부터는 `--build` 없이 실행한다.
- 좌표를 직접 정하려면 `--origin X Y Z`.
- 접속한 플레이어가 없으면 위치를 알 수 없어 안내 문구를 내고 끝난다. 게임에 들어간 뒤 실행하거나 `--origin`을 준다.
- 채팅 한글이 깨지면 `--ascii-chat`(영어 채팅). 서버를 `java -Dfile.encoding=UTF-8 -jar ...`로 켜도 된다.
- `--dry-run`은 Minecraft 없이 동작만 확인한다.

## 집 모형

```
      x=0        x=8        x=16
 z=0  +----------+----------+
      |  현관    |   거실    |      지붕은 유리라 위에서 내려다볼 수 있다
 z=8  +----------+----------+
      |  주방    |   침실    |
 z=16 +----------+----------+
 z=19   마당: 소리 종류별 누적 횟수 기둥
```

| 상황 | Minecraft 표시 |
| --- | --- |
| 중요 알림 (초인종, 노크 등) | 해당 방 바닥 3x3 과 천장 표시등, 방 가운데 기둥이 노랑 |
| 생활 알림 (주전자 등) | 초록 |
| 긴급 알림 (화재경보) | 모든 방 빨강 깜빡임, 지붕 테두리 빨강 깜빡임, 지붕 가운데에 경보 단계만큼 레드스톤 블록 |
| 확인 처리 | 표시등 소등, 채팅으로 확인 시각 |
| 누적 횟수 | 마당 기둥 높이 (긴급 레드스톤, 중요 금, 생활 에메랄드, 최대 12칸) |
