"""맵에 들어가는 모든 것(집, 표지판, 전망대)의 배치. make_datapack.py 와 시험 코드가 함께 쓴다.

집은 house.py 의 House.build() 로 짓는다. mc_sound_twin.py --build 와 같은 코드이므로
표시등, 경보 단계, 기둥 좌표가 프로그램이 바꾸는 좌표와 같다.
"""

from house import GLASS, MAP_ORIGIN, ROOM_CENTER, STONE_BRICK, WALL_H, YARD_Z, House
from sound_map import LEVEL_KO, ROOMS, SOUNDS

STANDING_SIGN = 63
SIGN_SOUTH, SIGN_NORTH = 0, 8        # 서 있는 표지판 방향(rotation): 글씨가 향하는 쪽
ROOM_EN = {"entrance": "Entrance", "living": "Living room", "kitchen": "Kitchen", "bedroom": "Bedroom"}
LEVEL_NAME = {3: "emergency", 2: "important", 1: "life"}


def spawn_of(origin):
    """전망대 위 스폰 좌표 (집 북쪽, 바닥보다 11칸 위)."""
    ox, oy, oz = origin
    return (ox + 8, oy + 11, oz - 10)


def build_scene(w, origin=MAP_ORIGIN):
    """w 는 setBlock / setBlocks / sign 을 가진 기록기. 스폰 좌표를 돌려준다."""
    ox, oy, oz = origin
    house = House(w, origin)
    house.build(list(SOUNDS))
    for i, (key, info) in enumerate(SOUNDS.items()):        # 기둥 받침을 등급 색으로 칠해 둔다
        house.set_pillar(i, key, LEVEL_NAME[info["level"]], 0, force=True)

    # 지붕 위 방 이름 (전망대가 있는 북쪽을 바라봄). 표시등 자리와 지붕 가운데(경보 단계)는 비운다.
    for room, (cx, cz) in ROOM_CENTER.items():
        w.sign(ox + cx, oy + WALL_H + 2, oz + cz - 2, SIGN_NORTH, [ROOMS[room], ROOM_EN[room]])

    # 마당 기둥 앞 이름표 (남쪽을 바라봄)
    for i, (key, info) in enumerate(SOUNDS.items()):
        w.sign(ox + i * 2, oy, oz + YARD_Z + 1, SIGN_SOUTH,
               [info["ko"], LEVEL_KO[info["level"]], key, f"x={ox + i * 2}"])

    # 집 북쪽 전망대 (높이 10)
    px0, px1, pz0, pz1, py = ox + 5, ox + 11, oz - 12, oz - 8, oy + 10
    w.setBlocks(px0, py, pz0, px1, py, pz1, STONE_BRICK)
    for x in (px0, px1):
        w.setBlocks(x, py + 1, pz0, x, py + 1, pz1, GLASS)
    w.setBlocks(px0, py + 1, pz0, px1, py + 1, pz0, GLASS)
    w.setBlocks(px0, py + 1, pz1, px0 + 1, py + 1, pz1, GLASS)
    w.setBlocks(px1 - 1, py + 1, pz1, px1, py + 1, pz1, GLASS)
    w.setBlocks(ox + 8, oy, pz0 + 2, ox + 8, py - 1, pz0 + 2, STONE_BRICK)   # 받침 기둥
    w.sign(ox + 7, py + 1, pz1, SIGN_NORTH, ["Sound Home", "디지털 트윈", f"기준점 {ox} {oy} {oz}", "남쪽이 집"])
    return spawn_of(origin)


class BlockRecorder:
    """기록기: 블록을 (x, y, z) -> (번호, data) 로 모은다. 시험에서 '있어야 할 맵'을 만들 때 쓴다."""

    def __init__(self):
        self.blocks = {}
        self.signs = {}

    def setBlock(self, x, y, z, block, data=0):
        self.blocks[(int(x), int(y), int(z))] = (int(block), int(data))

    def setBlocks(self, x0, y0, z0, x1, y1, z1, block, data=0):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    self.blocks[(x, y, z)] = (int(block), int(data))

    def postToChat(self, msg):
        pass

    def sign(self, x, y, z, facing, lines):
        self.setBlock(x, y, z, STANDING_SIGN, facing)
        self.signs[(x, y, z)] = (list(lines) + ["", "", "", ""])[:4]
