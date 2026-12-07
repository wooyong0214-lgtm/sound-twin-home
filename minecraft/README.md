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
| `world_soundhome/` | 집 모형이 미리 지어진 Minecraft 1.12.2 맵(월드) 파일. 좌표는 `mc_sound_twin.py`와 맞춰 두었다 |
| `map_guide.png` | 맵 좌표 안내도 (위에서 본 모습, 방 표시등과 기둥 좌표) |
| `make_map.py`, `map_guide.py` | 맵 파일과 안내도를 다시 만드는 스크립트 (`requirements-map.txt` 필요) |

## 준비

- Minecraft Java 서버(Spigot 또는 Paper)와 mcpi 호환 플러그인 RaspberryJuice (기본 포트 4711).
  수업의 Section 5 실습과 같은 서버를 쓰면 된다.
- 파이썬 패키지:

```bash
pip install -r minecraft/requirements.txt
```

## 맵 파일 쓰기 (권장)

`world_soundhome/`은 기본 평지 위에 집 모형, 방 이름 표지판, 마당 기둥 이름표, 전망대를 미리 지어 둔 월드다.
집을 `house.py`와 같은 코드로 지었으므로 `mc_sound_twin.py`가 바꾸는 표시등, 경보 단계, 기둥 좌표가 맵과 정확히 겹친다.

1. 서버 폴더(spigot 또는 paper jar 가 있는 곳)에 `world_soundhome` 폴더를 통째로 복사한다.
2. 서버의 `server.properties`를 고친다.

```
level-name=world_soundhome
gamemode=1
spawn-protection=0
```

3. 서버를 켜고 접속하면 집 북쪽 전망대(40, 15, 22)에서 남쪽의 집을 바라보며 시작한다.
4. `mc_sound_twin.py`는 `--build` 없이 실행한다. 좌표를 주지 않으면 맵 기준점(32, 4, 32)을 쓴다.

```bash
cd minecraft
python3 mc_sound_twin.py --mobius http://127.0.0.1:7579
```

| 위치 | 좌표 |
| --- | --- |
| 집 기준점 (북서쪽 모서리 바닥) | (32, 4, 32), 집은 X 32~48, Z 32~48 |
| 방 표시등 (바닥 3x3 가운데 / 천장) | 현관 (36, 4, 36), 거실 (44, 4, 36), 주방 (36, 4, 44), 침실 (44, 4, 44) / 천장은 Y=8 |
| 경보 단계 블록 | (40, 10~12, 40) |
| 마당 기둥 | Z=51, X=32(화재경보)부터 2칸 간격으로 50(물 틀어둠)까지, 높이 Y=4~15 |
| 스폰 (전망대) | (40, 15, 22) |

맵은 시간이 낮에 멈추고 날씨와 몹 생성이 꺼진 상태다. 다른 기준점으로 만들려면:

```bash
pip install -r minecraft/requirements-map.txt
python3 minecraft/make_map.py --origin 64 4 64 --out my_world
python3 minecraft/map_guide.py --world my_world --out my_world_guide.png
python3 minecraft/mc_sound_twin.py --origin 64 4 64
```

맵은 Minecraft 1.12.2 형식이다 (RaspberryJuice 공식 최신판 1.12.1 이 쓰는 버전).
더 새 버전 서버에 넣으면 서버가 월드를 새 형식으로 바꿔 열지만, 그 경우는 시험하지 않았다.

## 점검

게임에 접속한 상태에서 실행한다.

```bash
python3 minecraft/check_minecraft.py --mc-host 127.0.0.1 --mobius http://127.0.0.1:7579
```

포트 접속, 채팅, 블록 쓰기/읽기(플레이어 머리 위 20칸에 양털을 놓았다가 되돌림), 플레이어 위치, Mobius 조회, 매핑표 사본 일치를 확인한다.

## 실행

```bash
cd minecraft
python3 mc_sound_twin.py --mobius http://127.0.0.1:7579 --build    # 맵 파일 없이 지금 월드에 짓기
```

- 맵 파일을 쓰지 않을 때는 `--build`로 플레이어 옆에 집을 새로 짓는다. 좌표는 `house_origin.json`에 저장되고, 다음부터는 `--build` 없이 실행한다.
- 좌표 우선순위: `--origin X Y Z` > `house_origin.json` > (`--build`면 플레이어 옆, 아니면 맵 기준점 32 4 32).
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
