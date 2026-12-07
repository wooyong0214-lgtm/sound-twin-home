"""Minecraft 디지털 트윈 하우스: 집 모형 짓기, 방별 표시등, 마당의 누적 횟수 기둥.

좌표계 (위에서 본 모습, x 동쪽 / z 남쪽, 기준점 origin 은 집 북서쪽 모서리 바닥)

      x=0        x=8        x=16
 z=0  +----------+----------+
      |  현관    |   거실    |
      | entrance |  living  |
 z=8  +----------+----------+
      |  주방    |   침실    |
      | kitchen  | bedroom  |
 z=16 +----------+----------+
 z=19   마당: 소리 종류별 누적 횟수 기둥 (x = 0, 2, 4, ...)
"""

AIR, STONE_BRICK, PLANKS, GLASS, WOOL = 0, 98, 5, 20, 35
GOLD_BLOCK, EMERALD_BLOCK, REDSTONE_BLOCK, GLOWSTONE, GRASS = 41, 133, 152, 89, 2

# 양털 색 (data 값)
WHITE, LIME, YELLOW, GRAY, RED, LIGHT_GRAY = 0, 5, 4, 7, 14, 8
LEVEL_COLOR = {"emergency": RED, "important": YELLOW, "life": LIME}
LEVEL_PILLAR = {"emergency": REDSTONE_BLOCK, "important": GOLD_BLOCK, "life": EMERALD_BLOCK}

SIZE = 16
WALL_H = 4
ROOM_CENTER = {"entrance": (4, 4), "living": (12, 4), "kitchen": (4, 12), "bedroom": (12, 12)}
YARD_Z = 19
PILLAR_MAX = 12

# 맵 파일(world_soundhome, Minecraft 1.21.8 평지)의 집 기준점과 스폰. 1.21 평지의 땅 위 첫 칸은 Y=-60.
# 좌표는 게임 화면(F3)의 절대 좌표다. map_scene.py 와 make_datapack.py 도 이 값을 쓴다.
MAP_ORIGIN = (32, -60, 32)
MAP_SPAWN = (MAP_ORIGIN[0] + 8, MAP_ORIGIN[1] + 11, MAP_ORIGIN[2] - 10)


class House:
    def __init__(self, mc, origin):
        self.mc = mc
        self.ox, self.oy, self.oz = origin
        self.lamp_state = {}
        self.pillar_h = {}

    def _set(self, x, y, z, block, data=0):
        self.mc.setBlock(self.ox + x, self.oy + y, self.oz + z, block, data)

    def _fill(self, x0, y0, z0, x1, y1, z1, block, data=0):
        self.mc.setBlocks(self.ox + x0, self.oy + y0, self.oz + z0,
                          self.ox + x1, self.oy + y1, self.oz + z1, block, data)

    # ------------------------------------------------------------ 짓기
    def build(self, sound_keys):
        S, H = SIZE, WALL_H
        self._fill(-3, 0, -3, S + 3, H + 8, YARD_Z + 4, AIR)          # 터 고르기
        self._fill(-3, -1, -3, S + 3, -1, YARD_Z + 4, GRASS)          # 마당 잔디
        self._fill(0, 0, 0, S, 0, S, PLANKS)                          # 바닥
        self._fill(0, 1, 0, S, H, S, STONE_BRICK)                     # 외벽 덩어리
        self._fill(1, 1, 1, S - 1, H, S - 1, AIR)                     # 속 비우기
        self._fill(8, 1, 1, 8, H, S - 1, STONE_BRICK)                 # 칸막이 (세로)
        self._fill(1, 1, 8, S - 1, H, 8, STONE_BRICK)                 # 칸막이 (가로)
        for x, z in [(8, 4), (8, 12), (4, 8), (12, 8)]:               # 방 사이 문
            self._fill(x, 1, z, x, 2, z, AIR)
        self._fill(4, 1, 0, 4, 2, 0, AIR)                             # 현관문
        for x in (2, 6, 10, 14):                                      # 창문
            self._fill(x, 2, 0, x, 3, 0, GLASS)
            self._fill(x, 2, S, x, 3, S, GLASS)
        for z in (2, 6, 10, 14):
            self._fill(0, 2, z, 0, 3, z, GLASS)
            self._fill(S, 2, z, S, 3, z, GLASS)
        self._fill(0, H + 1, 0, S, H + 1, S, GLASS)                   # 유리 지붕 (위에서 내려다보기)

        for room in ROOM_CENTER:
            self.set_lamp(room, None, force=True)
        for i, key in enumerate(sound_keys):
            self.set_pillar(i, key, None, 0, force=True)

    # ------------------------------------------------------------ 표시등
    def set_lamp(self, room, level, force=False):
        """level: 'emergency' / 'important' / 'life' / None(꺼짐)"""
        if not force and self.lamp_state.get(room) == level:
            return
        self.lamp_state[room] = level
        cx, cz = ROOM_CENTER[room]
        color = LEVEL_COLOR.get(level, WHITE)
        self._fill(cx - 1, 0, cz - 1, cx + 1, 0, cz + 1, WOOL, color)  # 바닥 표시판 3x3
        if level is None:
            self._set(cx, WALL_H, cz, GLOWSTONE)                      # 평소 조명
            self._fill(cx, 1, cz, cx, 2, cz, AIR)
        else:
            self._set(cx, WALL_H, cz, WOOL, color)                    # 천장 표시등
            self._fill(cx, 1, cz, cx, 2, cz, WOOL, color)             # 방 가운데 기둥

    def set_all_lamps(self, level):
        for room in ROOM_CENTER:
            self.set_lamp(room, level)

    def set_roof_alarm(self, on):
        """긴급 경보 때 지붕 테두리를 빨간 양털로 바꿔 깜빡인다."""
        if self.lamp_state.get("_roof") == on:
            return
        self.lamp_state["_roof"] = on
        S, y = SIZE, WALL_H + 1
        block, data = (WOOL, RED) if on else (GLASS, 0)
        self._fill(0, y, 0, S, y, 0, block, data)
        self._fill(0, y, S, S, y, S, block, data)
        self._fill(0, y, 0, 0, y, S, block, data)
        self._fill(S, y, 0, S, y, S, block, data)

    def set_stage(self, stage):
        """지붕 가운데에 경보 단계만큼 레드스톤 블록을 쌓는다 (0이면 치움)."""
        if self.lamp_state.get("_stage") == stage:
            return
        self.lamp_state["_stage"] = stage
        c = SIZE // 2
        self._fill(c, WALL_H + 2, c, c, WALL_H + 4, c, AIR)
        if stage > 0:
            self._fill(c, WALL_H + 2, c, c, WALL_H + 1 + stage, c, REDSTONE_BLOCK)

    # ------------------------------------------------------------ 누적 횟수 기둥
    def set_pillar(self, index, key, level, count, force=False):
        h = min(int(count), PILLAR_MAX)
        if not force and self.pillar_h.get(key) == h:
            return
        self.pillar_h[key] = h
        x = index * 2
        self._fill(x, -1, YARD_Z, x, -1, YARD_Z, WOOL, LEVEL_COLOR.get(level, LIGHT_GRAY))
        self._fill(x, 0, YARD_Z, x, PILLAR_MAX, YARD_Z, AIR)
        if h > 0:
            self._fill(x, 0, YARD_Z, x, h - 1, YARD_Z, LEVEL_PILLAR.get(level, STONE_BRICK))


def map_origin_candidates(origin=None, spawn=None):
    """맵 집 기준점을 mcpi 좌표로 나타낸 후보.

    RaspberryJuice 는 config.yml 의 location 설정에 따라 좌표를 다르게 받는다.
      ABSOLUTE : 게임 화면(F3)의 좌표 그대로
      RELATIVE : 월드 스폰 지점을 (0, 0, 0) 으로 한 좌표 (플러그인 기본값)
    """
    origin = origin or MAP_ORIGIN
    spawn = spawn or MAP_SPAWN
    return [("ABSOLUTE", tuple(origin)), ("RELATIVE", tuple(o - s for o, s in zip(origin, spawn)))]


def locate_map(mc, origin=None, spawn=None):
    """맵의 집을 찾아 (좌표 방식, mcpi 좌표의 집 기준점) 을 돌려준다. 찾지 못하면 None.

    벽 모서리(석재 벽돌), 바닥(참나무 판자), 지붕 가운데(유리) 세 블록이 모두 맞는 쪽을 고른다.
    """
    for mode, (ox, oy, oz) in map_origin_candidates(origin, spawn):
        try:
            probe = [mc.getBlockWithData(ox, oy + 1, oz).id, mc.getBlockWithData(ox + 1, oy, oz + 1).id,
                     mc.getBlockWithData(ox + SIZE // 2, oy + WALL_H + 1, oz + SIZE // 2).id]
        except Exception:
            continue
        if probe == [STONE_BRICK, PLANKS, GLASS]:
            return mode, (ox, oy, oz)
    return None


class FakeMinecraft:
    """--dry-run 용. 실제 서버 없이 호출 내용을 출력한다."""

    def __init__(self, verbose=False):
        self.verbose = verbose
        self.calls = 0

    def setBlock(self, *a):
        self.calls += 1
        if self.verbose:
            print("[MC] setBlock", a)

    def setBlocks(self, *a):
        self.calls += 1
        if self.verbose:
            print("[MC] setBlocks", a)

    def postToChat(self, msg):
        print("[MC chat]", msg)

    class _Player:
        def getTilePos(self):
            class P:
                x, y, z = 0, 64, 0
            return P()

    player = _Player()
