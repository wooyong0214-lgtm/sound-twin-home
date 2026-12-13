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
| `world_soundhome/` | 집 모형이 미리 지어진 Minecraft 1.21.8 맵(월드). 실제 1.21.8 서버가 데이터팩으로 지은 것이다 |
| `datapack/soundhome/` | 맵을 짓는 데이터팩 (`/function soundhome:build`로 집을 처음 상태로 다시 짓기). 맵 안에도 들어 있다 |
| `map_guide.png` | 맵 좌표 안내도 (게임 화면 좌표, 위에서 본 모습) |
| `make_datapack.py`, `map_scene.py` | 데이터팩을 다시 만드는 스크립트와 맵 배치 |
| `map_guide.py`, `mcworld.py` | 맵 파일을 읽어 안내도를 그리는 스크립트 (`requirements-map.txt` 필요) |

## 준비

시험한 구성: Paper 1.21.8 (Spigot 1.21.8 과 같은 월드 형식, Spigot 을 바탕으로 만든 서버) + RaspberryJuice 1.12.1, Java 21.

1. `spigot-1.21.8.jar`가 있는 서버 폴더의 `plugins/`에 `raspberryjuice-1.12.1.jar`를 넣는다.
   1.12 용 플러그인이지만 Spigot 의 옛 플러그인 지원으로 동작한다. 켤 때 나오는
   `Legacy plugin RaspberryJuice v1.12.1 does not specify an api-version` 경고는 정상이다.
2. 파이썬 패키지:

```bash
pip install -r minecraft/requirements.txt
```

## 맵 파일 쓰기

`world_soundhome/`은 평지 위에 집 모형, 방 이름 표지판, 마당 기둥 이름표, 전망대를 지어 둔 1.21.8 월드다.
`house.py`와 같은 배치로 지었으므로 `mc_sound_twin.py`가 바꾸는 표시등, 경보 단계, 기둥 자리가 맵과 정확히 겹친다.

1. 서버 폴더에 `world_soundhome` 폴더를 통째로 복사한다.
2. 서버의 `server.properties`를 고친다.

```
level-name=world_soundhome
gamemode=creative
spawn-protection=0
```

3. 서버를 켜고 접속하면 집 북쪽 전망대에서 남쪽의 집을 바라보며 시작한다.
4. `mc_sound_twin.py`를 `--build` 없이 실행한다. 맵의 집을 스스로 찾는다.

```bash
cd minecraft
python3 mc_sound_twin.py --mobius http://127.0.0.1:7579
```

맵은 시간이 낮에 멈추고 날씨, 몹 생성, 불 번짐이 꺼진 상태다.
집이 망가지거나 처음 상태로 돌리고 싶으면 게임 안에서 `/function soundhome:build`, 좌표를 보려면 `/function soundhome:info`.

### 좌표 (게임 화면 F3 의 좌표)

| 위치 | 좌표 |
| --- | --- |
| 집 기준점 (북서쪽 모서리 바닥) | (32, -60, 32), 집은 X 32 ~ 48, Z 32 ~ 48, 유리 지붕 Y=-55 |
| 방 표시등 (바닥 3x3 가운데) | 현관 (36, -60, 36), 거실 (44, -60, 36), 주방 (36, -60, 44), 침실 (44, -60, 44) / 천장 표시등 Y=-56 |
| 경보 단계 블록 | (40, -54 ~ -52, 40) |
| 마당 기둥 | Z=51, X=32(화재경보)부터 2칸 간격으로 50(물 틀어둠)까지, 높이 Y=-60 ~ -49 |
| 스폰 (전망대) | (40, -49, 22) |

1.21 평지는 땅 위 첫 칸이 Y=-60 이다.

### RaspberryJuice 좌표 방식

RaspberryJuice 는 `plugins/RaspberryJuice/config.yml`의 `location` 값에 따라 파이썬 좌표를 다르게 받는다.

| 설정 | 파이썬(mcpi) 좌표 | 이 맵의 집 기준점 |
| --- | --- | --- |
| `RELATIVE` (기본값) | 월드 스폰(40, -49, 22)을 0, 0, 0 으로 한 좌표 = 화면 좌표 - 스폰 | (-8, -11, 10) |
| `ABSOLUTE` | 화면 좌표 그대로 | (32, -60, 32) |

`mc_sound_twin.py`와 `check_minecraft.py`는 두 자리를 모두 살펴 맵의 집이 있는 쪽을 골라 쓰므로 설정을 바꾸지 않아도 된다.
수업의 Section 5 코드처럼 직접 좌표를 적는 코드와 맞추려면 `location: ABSOLUTE`로 바꾸고 서버를 다시 켜면 화면 좌표를 그대로 쓸 수 있다.
게임 안에서 `/setworldspawn`으로 스폰을 옮기면 RELATIVE 방식의 좌표가 달라지므로 옮기지 않는다.

### 맵을 다른 자리에 만들기

`house.py`의 `MAP_ORIGIN`을 고친 뒤 데이터팩을 다시 만들고, 새 평지 월드의 `datapacks/`에 넣어 `/function soundhome:build`를 실행한다.

```bash
python3 minecraft/make_datapack.py
pip install -r minecraft/requirements-map.txt
python3 minecraft/map_guide.py --world <월드 폴더>
```

## 데모 촬영 준비 (Windows 노트북, 2026-12-13 확인)

노트북의 서버 폴더(`minecraft-server/`)는 아래 상태로 맞춰 두었다.

| 항목 | 값 |
| --- | --- |
| 서버 | Spigot 1.21.8 (`spigot-1.21.8.jar`), Java 25 |
| 플러그인 | `plugins/raspberryjuice-1.12.1.jar`, 설정은 기본값(`location: RELATIVE`, 포트 4711) 그대로 |
| 맵 | `world_soundhome/` (이 저장소의 맵을 복사한 것) |
| server.properties | `level-name=world_soundhome`, `gamemode=creative`, `force-gamemode=true`, `spawn-protection=0`, `difficulty=peaceful`, `spawn-monsters=false`, `pause-when-empty-seconds=-1` (바꾸기 전 파일은 `server.properties.bak_before_soundhome`) |
| 실행 | `start_server.bat`을 두 번 눌러 켜고, 끌 때는 그 창에 `stop` |

PowerShell 에서 직접 켤 때는 `-D` 옵션을 따옴표로 감싸야 한다 (감싸지 않으면 PowerShell 이 옵션을 둘로 나눠 `Could not find or load main class .encoding=UTF-8` 오류가 난다).

```powershell
java -Xms1G -Xmx4G "-Dfile.encoding=UTF-8" -jar spigot-1.21.8.jar nogui
```

촬영 순서

1. 서버를 켜고 Minecraft 1.21.8 클라이언트에서 멀티플레이 -> 서버 주소 `localhost`로 접속한다. 전망대 (40, -49, 22)에서 남쪽의 집을 바라보며 시작한다.
2. `python minecraft/check_minecraft.py --mobius http://127.0.0.1:7579`로 플레이어 위치까지 PASS 인지 본다.
3. `python minecraft/mc_sound_twin.py --mobius http://127.0.0.1:7579`를 켜 둔다.
4. 화면 구도: 전망대 시점이 기본이다. 방 표시등을 위에서 보이려면 채팅에 `/tp @s 40 -40 30 facing 40 -60 40`, 다시 전망대로 오려면 `/tp @s 40 -49 22 0 20`. `F1`로 손과 아이템 칸을 숨기면 화면이 깔끔하다.
5. 다시 찍기 전에는 `/function soundhome:build`로 집, 표시등, 마당 기둥을 처음 상태로 되돌린다.
   서버를 끈 상태라면 서버 폴더의 `world_soundhome`을 지우고 이 저장소의 `minecraft/world_soundhome`을 다시 복사해도 된다.

서버를 켤 때 나오는 `Missing data pack paper`(맵을 Paper 서버로 지어서 남은 기록)와 RaspberryJuice 의 `api-version` 경고는 동작과 상관없다.

## 점검

게임에 접속한 상태에서 실행한다.

```bash
python3 minecraft/check_minecraft.py --mc-host 127.0.0.1 --mobius http://127.0.0.1:7579
```

포트 접속, 채팅, 맵의 집 찾기(좌표 방식 판별), 블록 쓰기/읽기(플레이어 머리 위 20칸에 양털을 놓았다가 되돌림), 플레이어 위치, Mobius 조회, 매핑표 사본 일치를 확인한다.

## 실행

```bash
cd minecraft
python3 mc_sound_twin.py --mobius http://127.0.0.1:7579 --build    # 맵 파일 없이 지금 월드에 짓기
```

- 맵 파일을 쓰지 않을 때는 `--build`로 플레이어 옆에 집을 새로 짓는다. 좌표는 `house_origin.json`에 저장되고, 다음부터는 `--build` 없이 실행한다.
- 좌표 우선순위: `--origin X Y Z`(mcpi 좌표) > `house_origin.json` > (`--build`면 플레이어 옆, 아니면 맵의 집을 찾아서 사용).
- 접속한 플레이어가 없으면 위치를 알 수 없어 안내 문구를 내고 끝난다. 게임에 들어간 뒤 실행하거나 `--origin`을 준다.
- 채팅 한글은 Java 21 서버에서 그대로 나온다 (시험에서 확인). 서버 창(콘솔)에는 `??`로 보일 수 있지만 게임 화면과는 상관없다. 그래도 깨지면 `--ascii-chat`(영어 채팅).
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
