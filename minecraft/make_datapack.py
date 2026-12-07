"""Sound Home 맵을 짓는 Minecraft 1.21.8 데이터팩을 만든다.

map_scene.py 의 배치를 /fill, /setblock 명령으로 바꿔 data/soundhome/function/build.mcfunction 에 쓴다.
mc_sound_twin.py 가 mcpi 로 보내는 옛 블록 번호(양털 35:4 등)를 1.21.8 블록 이름으로 옮겨 적는다.

  python3 make_datapack.py                    # datapack/soundhome 생성
  게임 안에서:  /function soundhome:build      # 집을 처음 상태로 다시 짓기
               /function soundhome:info       # 좌표 안내
"""

import argparse
import json
import os
import shutil

from house import MAP_ORIGIN
from map_scene import STANDING_SIGN, build_scene

PACK_FORMAT = 81          # Minecraft 1.21.7 ~ 1.21.8
WOOL = ["white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray",
        "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black"]
NAMES = {0: "air", 2: "grass_block", 5: "oak_planks", 20: "glass", 41: "gold_block", 89: "glowstone",
         98: "stone_bricks", 133: "emerald_block", 152: "redstone_block"}


def block_name(block, data=0):
    """mcpi 옛 블록 번호 -> 1.21.8 블록 이름"""
    if block == 35:
        return f"minecraft:{WOOL[data]}_wool"
    if block == STANDING_SIGN:
        return f"minecraft:oak_sign[rotation={data}]"
    return "minecraft:" + NAMES[block]


class CommandWriter:
    def __init__(self):
        self.cmds = []

    def setBlock(self, x, y, z, block, data=0):
        self.cmds.append(f"setblock {x} {y} {z} {block_name(block, data)}")

    def setBlocks(self, x0, y0, z0, x1, y1, z1, block, data=0):
        self.cmds.append(f"fill {x0} {y0} {z0} {x1} {y1} {z1} {block_name(block, data)}")

    def postToChat(self, msg):
        pass

    def sign(self, x, y, z, facing, lines):
        msgs = ",".join(json.dumps(t, ensure_ascii=False) for t in (list(lines) + ["", "", "", ""])[:4])
        self.cmds.append(f"setblock {x} {y} {z} minecraft:oak_sign[rotation={facing}]"
                         f"{{front_text:{{messages:[{msgs}]}},is_waxed:1b}}")


def make_datapack(out, origin=MAP_ORIGIN):
    w = CommandWriter()
    spawn = build_scene(w, origin)
    ox, oy, oz = origin
    head = [
        "# Sound Home 디지털 트윈 맵 (Minecraft 1.21.8). make_datapack.py 가 만든 파일이다.",
        f"# 집 기준점 {ox} {oy} {oz}. house.py 와 같은 좌표로 집을 처음 상태(표시등 꺼짐)로 다시 짓는다.",
        "gamerule doDaylightCycle false",
        "gamerule doWeatherCycle false",
        "gamerule doMobSpawning false",
        "gamerule doFireTick false",
        "gamerule keepInventory true",
        "gamerule announceAdvancements false",
        "gamerule spawnRadius 0",
        "time set 6000",
        "weather clear",
        f"setworldspawn {spawn[0]} {spawn[1]} {spawn[2]} 0",
    ]
    tail = ['tellraw @a {"text":"[Sound Home] 집을 다시 지었습니다. 좌표 안내: /function soundhome:info"}']
    info = [
        '# 좌표 안내',
        f'tellraw @a {{"text":"[Sound Home] 집 기준점 {ox} {oy} {oz} / 스폰(전망대) {spawn[0]} {spawn[1]} {spawn[2]}"}}',
        f'tellraw @a {{"text":"현관 {ox + 4} {oy} {oz + 4}, 거실 {ox + 12} {oy} {oz + 4}, '
        f'주방 {ox + 4} {oy} {oz + 12}, 침실 {ox + 12} {oy} {oz + 12}"}}',
        f'tellraw @a {{"text":"마당 기둥 Z={oz + 19}, X={ox}~{ox + 18} (2칸 간격)"}}',
    ]
    if os.path.exists(out):
        shutil.rmtree(out)
    fdir = os.path.join(out, "data", "soundhome", "function")
    os.makedirs(fdir)
    with open(os.path.join(out, "pack.mcmeta"), "w", encoding="utf-8") as f:
        json.dump({"pack": {"pack_format": PACK_FORMAT,
                            "description": "Sound Home 디지털 트윈 맵 (Minecraft 1.21.8)"}}, f, ensure_ascii=False, indent=2)
    with open(os.path.join(fdir, "build.mcfunction"), "w", encoding="utf-8") as f:
        f.write("\n".join(head + w.cmds + tail) + "\n")
    with open(os.path.join(fdir, "info.mcfunction"), "w", encoding="utf-8") as f:
        f.write("\n".join(info) + "\n")
    return spawn, len(w.cmds)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(here, "datapack", "soundhome"))
    ap.add_argument("--origin", type=int, nargs=3, metavar=("X", "Y", "Z"), default=list(MAP_ORIGIN))
    a = ap.parse_args()
    spawn, n = make_datapack(a.out, tuple(a.origin))
    print(f"[DATAPACK] {a.out} (pack_format {PACK_FORMAT}, 블록 명령 {n}개, 스폰 {spawn})")


if __name__ == "__main__":
    main()
