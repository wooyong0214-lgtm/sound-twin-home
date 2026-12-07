"""Sound Home 디지털 트윈용 Minecraft 1.12.2 월드(맵) 파일을 만든다.

mc_sound_twin.py --build 가 mcpi 로 짓는 집을 house.py 의 같은 코드로 메모리에 지은 뒤,
안내 표지판과 전망대를 더해 Minecraft 1.12.2 월드 폴더(level.dat, region/*.mca)로 저장한다.
그래서 이 맵의 표시등, 기둥, 지붕 좌표는 mc_sound_twin.py 가 바꾸는 좌표와 정확히 같다.

  python3 make_map.py                          # world_soundhome/ 생성 (기준점 house.MAP_ORIGIN)
  python3 make_map.py --origin 64 4 64 --out my_world

필요한 패키지: nbtlib (pip install nbtlib)
"""

import argparse
import io
import json
import os
import shutil
import struct
import time
import zlib

import nbtlib
import numpy as np
from nbtlib.tag import Byte, ByteArray, Compound, Double, Int, IntArray, List, Long, String

from house import (AIR, GLASS, GRASS, MAP_ORIGIN, PILLAR_MAX, ROOM_CENTER, SIZE, STONE_BRICK, WALL_H, YARD_Z,
                   House)
from sound_map import LEVEL_KO, ROOMS, SOUNDS

DATA_VERSION = 1343                  # Minecraft 1.12.2
BEDROCK, DIRT = 7, 3
STANDING_SIGN = 63
SIGN_SOUTH, SIGN_NORTH = 0, 8        # 서 있는 표지판의 방향(data 값): 글씨가 향하는 쪽
GROUND = [(0, BEDROCK), (1, DIRT), (2, DIRT), (3, GRASS)]   # 기본 평지(Classic Flat) 층
FLAT_OPTIONS = "3;minecraft:bedrock,2*minecraft:dirt,minecraft:grass;1;"
TRANSPARENT = {AIR, GLASS, STANDING_SIGN}   # 높이 지도(HeightMap)를 셀 때 빛을 막지 않는 블록
ROOM_EN = {"entrance": "Entrance", "living": "Living room", "kitchen": "Kitchen", "bedroom": "Bedroom"}


class WorldWriter:
    """mcpi Minecraft 객체와 같은 setBlock / setBlocks 를 받아 블록을 메모리에 모은다."""

    def __init__(self):
        self.blocks = {}   # (x, y, z) -> (id, data)
        self.signs = {}    # (x, y, z) -> [줄1, 줄2, 줄3, 줄4]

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


def build_scene(origin):
    """집, 표지판, 전망대를 지은 WorldWriter 와 스폰 좌표를 돌려준다."""
    ox, oy, oz = origin
    w = WorldWriter()
    house = House(w, origin)
    house.build(list(SOUNDS))                     # mc_sound_twin.py --build 와 같은 코드
    level_name = {3: "emergency", 2: "important", 1: "life"}
    for i, (key, info) in enumerate(SOUNDS.items()):   # 기둥 받침을 등급 색으로 미리 칠해 둔다
        house.set_pillar(i, key, level_name[info["level"]], 0, force=True)

    # 지붕 위 방 이름 (전망대가 있는 북쪽을 바라봄). 표시등(cx, cz)과 경보 단계 자리(8, 8)는 비워 둔다.
    for room, (cx, cz) in ROOM_CENTER.items():
        w.sign(ox + cx, oy + WALL_H + 2, oz + cz - 2, SIGN_NORTH, [ROOMS[room], ROOM_EN[room]])

    # 마당 기둥 앞 이름표 (남쪽을 바라봄)
    for i, (key, info) in enumerate(SOUNDS.items()):
        w.sign(ox + i * 2, oy, oz + YARD_Z + 1, SIGN_SOUTH,
               [info["ko"], LEVEL_KO[info["level"]], key, f"x={ox + i * 2}"])

    # 집 북쪽의 전망대 (높이 10). 처음 접속하면 남쪽(집 방향)을 바라보며 여기에 선다.
    px0, px1, pz0, pz1, py = ox + 5, ox + 11, oz - 12, oz - 8, oy + 10
    w.setBlocks(px0, py, pz0, px1, py, pz1, STONE_BRICK)
    for x in (px0, px1):
        w.setBlocks(x, py + 1, pz0, x, py + 1, pz1, GLASS)
    w.setBlocks(px0, py + 1, pz0, px1, py + 1, pz0, GLASS)
    w.setBlocks(px0, py + 1, pz1, px0 + 1, py + 1, pz1, GLASS)
    w.setBlocks(px1 - 1, py + 1, pz1, px1, py + 1, pz1, GLASS)
    w.setBlocks(ox + 8, oy, pz0 + 2, ox + 8, py - 1, pz0 + 2, STONE_BRICK)   # 받침 기둥
    w.sign(ox + 7, py + 1, pz1, SIGN_NORTH,
           ["Sound Home", "디지털 트윈", f"기준점 {ox} {oy} {oz}", "남쪽이 집"])
    spawn = (ox + 8, py + 1, oz - 10)
    return w, spawn


def chunk_nbt(cx, cz, blocks, signs):
    """한 청크(16x16)를 Minecraft 1.12.2 Anvil 형식의 NBT 로 만든다."""
    top = max([y for (x, y, z) in blocks if x >> 4 == cx and z >> 4 == cz] + [3])
    n_sec = top // 16 + 1
    ids = np.zeros((n_sec * 16, 16, 16), np.uint8)    # [y, z, x]
    meta = np.zeros((n_sec * 16, 16, 16), np.uint8)
    for y, b in GROUND:
        ids[y, :, :] = b
    for (x, y, z), (b, d) in blocks.items():
        if x >> 4 == cx and z >> 4 == cz and 0 <= y < n_sec * 16:
            ids[y, z & 15, x & 15] = b
            meta[y, z & 15, x & 15] = d

    opaque = ~np.isin(ids, list(TRANSPARENT))
    height = np.zeros((16, 16), np.int32)              # [z, x]
    for z in range(16):
        for x in range(16):
            ys = np.nonzero(opaque[:, z, x])[0]
            height[z, x] = ys.max() + 1 if len(ys) else 0

    sections = []
    for s in range(n_sec):
        bid = ids[s * 16:(s + 1) * 16]
        if s > 0 and not bid.any():
            continue
        dat = meta[s * 16:(s + 1) * 16].reshape(-1)
        ys = (np.arange(16) + s * 16)[:, None, None]
        sky = np.where(ys >= height[None, :, :], 15, 0).astype(np.uint8).reshape(-1)
        pack = lambda a: (a[0::2] | (a[1::2] << 4)).astype(np.uint8).view(np.int8)   # 4비트씩 두 칸
        sections.append(Compound({
            "Y": Byte(s),
            "Blocks": ByteArray(bid.reshape(-1).view(np.int8)),
            "Data": ByteArray(pack(dat)),
            "SkyLight": ByteArray(pack(sky)),
            "BlockLight": ByteArray(np.zeros(2048, np.int8)),
        }))

    tiles = [Compound({"id": String("minecraft:sign"), "x": Int(x), "y": Int(y), "z": Int(z),
                       **{f"Text{i + 1}": String(json.dumps({"text": t}, ensure_ascii=False))
                          for i, t in enumerate(lines)}})
             for (x, y, z), lines in signs.items() if x >> 4 == cx and z >> 4 == cz]

    level = Compound({
        "xPos": Int(cx), "zPos": Int(cz), "LastUpdate": Long(0), "InhabitedTime": Long(0),
        "V": Byte(1), "TerrainPopulated": Byte(1),
        "LightPopulated": Byte(0),        # 0: 서버가 처음 불러올 때 빛을 다시 계산한다
        "Biomes": ByteArray(np.full(256, 1, np.int8)),
        "HeightMap": IntArray(height.reshape(-1)),
        "Sections": List[Compound](sections),
        "Entities": List[Compound]([]),
        "TileEntities": List[Compound](tiles),
    })
    buf = io.BytesIO()
    nbtlib.File({"DataVersion": Int(DATA_VERSION), "Level": level}).write(buf)
    return buf.getvalue()


def write_regions(world_dir, chunks):
    """chunks: {(cx, cz): 압축 전 NBT 바이트} 를 region/r.X.Z.mca 파일들로 쓴다."""
    os.makedirs(os.path.join(world_dir, "region"), exist_ok=True)
    regions = {}
    for (cx, cz), raw in chunks.items():
        regions.setdefault((cx >> 5, cz >> 5), {})[(cx & 31, cz & 31)] = raw
    now = int(time.time())
    for (rx, rz), items in regions.items():
        header, body, sector = bytearray(8192), bytearray(), 2
        for (lx, lz), raw in sorted(items.items()):
            comp = zlib.compress(raw)
            data = struct.pack(">IB", len(comp) + 1, 2) + comp       # 2 = zlib
            n = (len(data) + 4095) // 4096
            data += b"\0" * (n * 4096 - len(data))
            i = 4 * (lx + lz * 32)
            header[i:i + 4] = struct.pack(">I", (sector << 8) | n)
            header[4096 + i:4096 + i + 4] = struct.pack(">I", now)
            body += data
            sector += n
        with open(os.path.join(world_dir, "region", f"r.{rx}.{rz}.mca"), "wb") as f:
            f.write(header + body)
    return sorted(regions)


def write_level_dat(world_dir, spawn, name):
    rules = {"doDaylightCycle": "false", "doWeatherCycle": "false", "doMobSpawning": "false",
             "spawnRadius": "0", "keepInventory": "true", "announceAdvancements": "false"}
    data = Compound({
        "version": Int(19133), "DataVersion": Int(DATA_VERSION),
        "Version": Compound({"Id": Int(DATA_VERSION), "Name": String("1.12.2"), "Snapshot": Byte(0)}),
        "LevelName": String(name),
        "generatorName": String("flat"), "generatorVersion": Int(0), "generatorOptions": String(FLAT_OPTIONS),
        "RandomSeed": Long(20261207), "MapFeatures": Byte(0),
        "GameType": Int(1), "Difficulty": Byte(0), "DifficultyLocked": Byte(0), "hardcore": Byte(0),
        "allowCommands": Byte(1), "initialized": Byte(1),
        "SpawnX": Int(spawn[0]), "SpawnY": Int(spawn[1]), "SpawnZ": Int(spawn[2]),
        "Time": Long(6000), "DayTime": Long(6000), "LastPlayed": Long(int(time.time() * 1000)),
        "raining": Byte(0), "rainTime": Int(1000000), "thundering": Byte(0), "thunderTime": Int(1000000),
        "clearWeatherTime": Int(1000000),
        "GameRules": Compound({k: String(v) for k, v in rules.items()}),
        "BorderCenterX": Double(0), "BorderCenterZ": Double(0), "BorderSize": Double(60000000),
        "BorderSafeZone": Double(5), "BorderWarningBlocks": Double(5), "BorderWarningTime": Double(15),
        "BorderSizeLerpTarget": Double(60000000), "BorderSizeLerpTime": Long(0), "BorderDamagePerBlock": Double(0.2),
    })
    nbtlib.File({"Data": data}, gzipped=True).save(os.path.join(world_dir, "level.dat"))


def make_world(out, origin, name="Sound Home"):
    w, spawn = build_scene(origin)
    xs = [x for x, _, _ in w.blocks]
    zs = [z for _, _, z in w.blocks]
    pad = 16   # 둘레에 평지 청크 한 겹을 더 둔다
    chunk_keys = [(cx, cz) for cx in range((min(xs) - pad) >> 4, ((max(xs) + pad) >> 4) + 1)
                  for cz in range((min(zs) - pad) >> 4, ((max(zs) + pad) >> 4) + 1)]
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)
    regions = write_regions(out, {k: chunk_nbt(*k, w.blocks, w.signs) for k in chunk_keys})
    write_level_dat(out, spawn, name)
    with open(os.path.join(out, "soundhome_map.json"), "w", encoding="utf-8") as f:
        json.dump({"minecraft": "1.12.2", "origin": list(origin), "spawn": list(spawn),
                   "rooms": {r: [origin[0] + cx, origin[1], origin[2] + cz] for r, (cx, cz) in ROOM_CENTER.items()},
                   "pillars": {k: [origin[0] + i * 2, origin[1], origin[2] + YARD_Z] for i, k in enumerate(SOUNDS)},
                   "house_box": [list(origin), [origin[0] + SIZE, origin[1] + WALL_H + 1, origin[2] + SIZE]],
                   "pillar_max": PILLAR_MAX},
                  f, ensure_ascii=False, indent=2)
    return w, spawn, chunk_keys, regions


def main():
    ap = argparse.ArgumentParser(description="Sound Home Minecraft 1.12.2 월드 만들기")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "world_soundhome"))
    ap.add_argument("--origin", type=int, nargs=3, metavar=("X", "Y", "Z"), default=list(MAP_ORIGIN),
                    help="집 기준점 (기본 평지라 바닥 높이 Y=4)")
    ap.add_argument("--name", default="Sound Home")
    a = ap.parse_args()
    w, spawn, chunks, regions = make_world(a.out, tuple(a.origin), a.name)
    print(f"[MAP] {a.out}")
    print(f"      Minecraft 1.12.2 평지 월드, 청크 {len(chunks)}개, region {regions}")
    print(f"      집 기준점 {tuple(a.origin)}, 스폰(전망대) {spawn}, 표지판 {len(w.signs)}개")
    if tuple(a.origin) != tuple(MAP_ORIGIN):
        print(f"      기준점을 바꿨으므로 mc_sound_twin.py 에 --origin {' '.join(map(str, a.origin))} 을 주세요")


if __name__ == "__main__":
    main()
