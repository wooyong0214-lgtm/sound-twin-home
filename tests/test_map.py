"""맵 파일(minecraft/world_soundhome, Minecraft 1.21.8) 검증.

1) 월드 파일: level.dat(1.21.8, 스폰, 게임 규칙, 데이터팩), 맵에 있어야 할 모든 블록과 표지판 글씨
2) mc_sound_twin.py 를 좌표 지정 없이 실행했을 때 맵의 집을 찾아 표시등, 경보 단계, 기둥을 정확히 바꾸고
   알림 확인 뒤에는 기둥 말고는 원래대로 돌아오는지.
   - mcpi 에뮬레이터 + RaspberryJuice ABSOLUTE 좌표 방식
   - mcpi 에뮬레이터 + RaspberryJuice RELATIVE 좌표 방식 (플러그인 기본값)
   - --real-mc 를 주면 실제 서버(맵을 연 Spigot/Paper 1.21.8 + RaspberryJuice)에서도

  python3 tests/test_map.py [--world minecraft/world_soundhome] [--real-mc 127.0.0.1:4711]
  (nbtlib, mcpi, requests 필요)
"""

import argparse
import filecmp
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MC = os.path.join(ROOT, "minecraft")
OUT = os.path.join(ROOT, "tests", "media", "map_test")
sys.path.insert(0, MC)

from mcpi.minecraft import Minecraft  # noqa: E402

from house import MAP_ORIGIN, MAP_SPAWN, PILLAR_MAX, ROOM_CENTER, SIZE, WALL_H, YARD_Z, locate_map  # noqa: E402
from make_datapack import PACK_FORMAT, block_name  # noqa: E402
from map_scene import BlockRecorder, build_scene  # noqa: E402
from mcworld import World  # noqa: E402
from sound_map import SOUNDS  # noqa: E402

results = []


def ok(name, cond, detail=""):
    results.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""), flush=True)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- 1) 월드 파일
def check_world_file(world_dir):
    w = World(world_dir)
    lv = w.level()
    rules = lv["GameRules"]
    ok("level.dat: Minecraft 1.21.8", int(lv["DataVersion"]) == 4440 and str(lv["Version"]["Name"]) == "1.21.8",
       f"DataVersion {int(lv['DataVersion'])}")
    ok("level.dat: 스폰 = 전망대", (int(lv["SpawnX"]), int(lv["SpawnY"]), int(lv["SpawnZ"])) == MAP_SPAWN, str(MAP_SPAWN))
    gen = lv["WorldGenSettings"]["dimensions"]["minecraft:overworld"]["generator"]
    ok("level.dat: 평지 월드, 낮 고정, 날씨와 몹 생성 꺼짐",
       str(gen["type"]) == "minecraft:flat" and str(rules["doDaylightCycle"]) == "false"
       and str(rules["doWeatherCycle"]) == "false" and str(rules["doMobSpawning"]) == "false")
    packs = [str(p) for p in lv["DataPacks"]["Enabled"]]
    src = os.path.join(MC, "datapack", "soundhome")
    dst = os.path.join(world_dir, "datapacks", "soundhome")
    same = all(filecmp.cmp(os.path.join(src, f), os.path.join(dst, f), shallow=False)
               for f in ("pack.mcmeta", "data/soundhome/function/build.mcfunction",
                         "data/soundhome/function/info.mcfunction"))
    meta = json.load(open(os.path.join(dst, "pack.mcmeta"), encoding="utf-8"))
    ok("데이터팩 soundhome: 켜져 있고 minecraft/datapack 과 같음",
       "file/soundhome" in packs and same and meta["pack"]["pack_format"] == PACK_FORMAT, f"pack_format {PACK_FORMAT}")

    rec = BlockRecorder()
    build_scene(rec)
    bad, dirt = [], 0
    for (x, y, z), (b, d) in rec.blocks.items():
        want = block_name(b, d).split("[")[0]
        name, props = w.block(x, y, z)
        if name == want and (b != 63 or props.get("rotation") == str(d)):
            continue
        # 바닥 판자 아래 잔디는 빛을 못 받아 게임이 흙으로 바꾼다 (Minecraft 의 정상 동작)
        if want == "minecraft:grass_block" and name == "minecraft:dirt" and w.block(x, y + 1, z)[0] != "minecraft:air":
            dirt += 1
            continue
        bad.append(((x, y, z), want, name))
    ok("맵 블록이 map_scene.py 배치와 같음", not bad, f"{len(rec.blocks)}칸 확인 (바닥 아래 흙 {dirt}칸), 다른 칸 {bad[:3]}")
    texts = {}
    for p in rec.signs:
        be = w.block_entity(*p)
        texts[p] = [str(m) for m in be["front_text"]["messages"]] if be is not None else None
    ok("표지판 글씨 15개 (한글 포함, 밀랍 칠해 고정)",
       texts == rec.signs and all(int(w.block_entity(*p)["is_waxed"]) == 1 for p in rec.signs),
       f"예: {texts.get((MAP_ORIGIN[0] + 4, MAP_ORIGIN[1] + WALL_H + 2, MAP_ORIGIN[2] + 2))}")


# ---------------------------------------------------------------- 2) 프로그램과 좌표 맞추기
def key_positions(o):
    """확인할 칸들 (mcpi 좌표): 표시등, 지붕 테두리, 경보 단계, 기둥, 표지판 자리"""
    ox, oy, oz = o
    pos = set()
    for cx, cz in ROOM_CENTER.values():
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                pos.add((ox + cx + dx, oy, oz + cz + dz))
        pos.update({(ox + cx, oy + 1, oz + cz), (ox + cx, oy + 2, oz + cz), (ox + cx, oy + WALL_H, oz + cz)})
        pos.add((ox + cx, oy + WALL_H + 2, oz + cz - 2))
    for i in range(SIZE + 1):
        pos.update({(ox + i, oy + WALL_H + 1, oz), (ox + i, oy + WALL_H + 1, oz + SIZE),
                    (ox, oy + WALL_H + 1, oz + i), (ox + SIZE, oy + WALL_H + 1, oz + i)})
    for i in range(3):
        pos.add((ox + SIZE // 2, oy + WALL_H + 2 + i, oz + SIZE // 2))
    for i in range(len(SOUNDS)):
        pos.add((ox + i * 2, oy + 0, oz + YARD_Z + 1))
        for y in range(-1, PILLAR_MAX + 1):
            pos.add((ox + i * 2, oy + y, oz + YARD_Z))
    return pos


def run_twin_scenario(label, host, port, mobius, post_alert, post_stats, twin_dir):
    mc = Minecraft.create(host, port)
    found = locate_map(mc)
    ok(f"{label}: 맵의 집 찾기", found is not None, f"{found}")
    if not found:
        return
    mode, o = found
    ox, oy, oz = o
    keys = key_positions(o)
    before = {p: tuple(mc.getBlockWithData(*p)) for p in keys}

    counts = {k: 0 for k in SOUNDS}
    counts.update({"doorbell": 3, "fire_alarm": 1})
    post_stats({"counts": counts, "unacked": 1})
    post_alert(state="active", sound="doorbell", level="important", room="entrance", stage=1, time="2026-12-07 10:00:00")
    log_path = os.path.join(OUT, f"twin_{label.replace(' ', '_')}.log")
    log = open(log_path, "w")
    twin = subprocess.Popen([sys.executable, "-u", "mc_sound_twin.py", "--mobius", mobius, "--mc-host", host,
                             "--mc-port", str(port), "--interval", "0.2"],
                            cwd=twin_dir, stdout=log, stderr=subprocess.STDOUT)
    try:
        def blk(x, y, z):
            return tuple(mc.getBlockWithData(x, y, z))

        time.sleep(4)
        ex, ez = ROOM_CENTER["entrance"]
        ok(f"{label}: 초인종 -> 현관 표시등(바닥, 천장) 노랑",
           blk(ox + ex, oy, oz + ez) == (35, 4) and blk(ox + ex, oy + WALL_H, oz + ez) == (35, 4),
           f"게임 화면 좌표 ({MAP_ORIGIN[0] + ex}, {MAP_ORIGIN[1]}, {MAP_ORIGIN[2] + ez})")
        others_off = all(blk(ox + cx, oy, oz + cz) == (35, 0) and blk(ox + cx, oy + WALL_H, oz + cz) == (89, 0)
                         for r, (cx, cz) in ROOM_CENTER.items() if r != "entrance")
        bx = ox + list(SOUNDS).index("doorbell") * 2
        col = [blk(bx, oy + i, oz + YARD_Z)[0] for i in range(4)]
        ok(f"{label}: 다른 방 그대로, 초인종 기둥 금 블록 3칸", others_off and col == [41, 41, 41, 0], f"{col}")

        post_alert(state="active", sound="fire_alarm", level="emergency", room="all", stage=2,
                   time="2026-12-07 10:01:00")
        reds = set()
        for _ in range(12):
            time.sleep(0.3)
            reds.add(sum(blk(ox + cx, oy, oz + cz) == (35, 14) for cx, cz in ROOM_CENTER.values()))
        c = SIZE // 2
        stage = [blk(ox + c, oy + WALL_H + 2 + i, oz + c)[0] for i in range(3)]
        ok(f"{label}: 화재경보 2단계 -> 네 방 빨강 깜빡임, 지붕 레드스톤 2칸",
           4 in reds and 0 in reds and stage == [152, 152, 0], f"빨간 방 수 {sorted(reds)}, 단계 칸 {stage}")

        post_alert(state="acked", sound="fire_alarm", level="emergency", room="all", stage=2,
                   time="2026-12-07 10:01:00", acked_time="2026-12-07 10:01:05")
        time.sleep(2.5)
        after = {p: blk(*p) for p in keys}
        pillar_xz = {(ox + i * 2, oz + YARD_Z) for i in range(len(SOUNDS))}
        changed = [p for p in keys if before[p] != after[p]]
        outside = [p for p in changed if (p[0], p[2]) not in pillar_xz]
        ok(f"{label}: 확인 뒤 표시등, 지붕, 표지판 원래대로 (바뀐 곳은 기둥뿐)", not outside,
           f"확인한 칸 {len(keys)}, 바뀐 칸 {len(changed)}, 기둥 밖 {outside[:3]}")
    finally:
        twin.terminate()
        twin.wait(timeout=5)
        log.close()
    ok(f"{label}: mc_sound_twin 이 좌표 방식을 스스로 알아냄 ({mode})",
       f"좌표 방식 {mode}" in open(log_path, encoding="utf-8").read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", default=os.path.join(MC, "world_soundhome"))
    ap.add_argument("--real-mc", default=None, metavar="HOST:PORT", help="맵을 연 실제 서버에서도 시험")
    a = ap.parse_args()
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)

    check_world_file(a.world)

    fake = load_module("fake_mcpi_server", os.path.join(ROOT, "tests", "fake_mcpi_server.py"))
    mock = load_module("mock_mobius", os.path.join(ROOT, "tests", "mock_mobius.py"))
    mock.Handler.log_message = lambda *x: None
    mob_port, mc_port = 7599, 4799
    threading.Thread(target=mock.ThreadingHTTPServer(("127.0.0.1", mob_port), mock.Handler).serve_forever,
                     daemon=True).start()
    threading.Thread(target=fake.Server(("127.0.0.1", mc_port), fake.Handler).serve_forever, daemon=True).start()
    mobius = f"http://127.0.0.1:{mob_port}"

    def post(path, ty, body):
        req = urllib.request.Request(mobius + path, data=json.dumps(body, ensure_ascii=False).encode(), method="POST",
                                     headers={"Content-Type": f"application/json;ty={ty}", "X-M2M-Origin": "STest",
                                              "X-M2M-RI": "t", "Accept": "application/json"})
        urllib.request.urlopen(req, timeout=3).read()

    post("/Mobius", 2, {"m2m:ae": {"rn": "SoundHome", "api": "t", "rr": True}})
    for cnt in ("sound", "alert", "stats"):
        post("/Mobius/SoundHome", 3, {"m2m:cnt": {"rn": cnt}})

    def post_alert(**kw):
        post("/Mobius/SoundHome/alert", 4, {"m2m:cin": {"con": kw}})

    def post_stats(con):
        post("/Mobius/SoundHome/stats", 4, {"m2m:cin": {"con": con}})

    twin_dir = os.path.join(OUT, "twin")      # 저장된 house_origin.json 이 없는 깨끗한 사본
    os.makedirs(twin_dir)
    for f in ("mc_sound_twin.py", "house.py", "mobius_client.py", "sound_map.py"):
        shutil.copy(os.path.join(MC, f), twin_dir)

    print("(월드 파일을 에뮬레이터에 불러오는 중...)", flush=True)
    fake.load_world(a.world, MAP_ORIGIN[0] - 4, MAP_ORIGIN[0] + SIZE + 6, MAP_ORIGIN[1] - 2, MAP_ORIGIN[1] + 15,
                    MAP_ORIGIN[2] - 13, MAP_ORIGIN[2] + YARD_Z + 3)
    original = dict(fake.world)
    for mode, spawn in (("ABSOLUTE", (0, 0, 0)), ("RELATIVE", MAP_SPAWN)):
        fake.world.clear()
        fake.world.update(original)
        fake.OPTS["spawn"] = spawn
        fake.OPTS["player"] = None
        run_twin_scenario(f"에뮬레이터 {mode}", "127.0.0.1", mc_port, mobius, post_alert, post_stats, twin_dir)

    if a.real_mc:
        host, port = a.real_mc.split(":")
        run_twin_scenario("실제 서버", host, int(port), mobius, post_alert, post_stats, twin_dir)

    print(f"== 맵 시험 결과: PASS {sum(results)}, FAIL {len(results) - sum(results)} ==")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
