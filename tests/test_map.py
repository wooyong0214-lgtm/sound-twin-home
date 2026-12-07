"""맵 파일(minecraft/make_map.py) 검증.

1) 만든 월드를 anvil-parser 로 다시 읽어 모든 청크의 모든 블록이 house.py 가 지은 것과 같은지
2) Amulet(설치되어 있으면)으로 핵심 블록, 표지판, level.dat 을 따로 읽어 확인
3) 월드를 mcpi 에뮬레이터에 불러오고 시험용 Mobius 에 알림을 넣어, mc_sound_twin.py 를 좌표 지정 없이 실행했을 때
   맵 속 표시등, 경보 단계, 기둥 좌표가 정확히 바뀌고 알림 확인 뒤에는 기둥 말고는 원래 맵으로 돌아오는지

  python3 tests/test_map.py      (nbtlib, anvil-parser, mcpi, requests 필요. amulet-core 는 있으면 사용)
"""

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

import anvil  # noqa: E402
import nbtlib  # noqa: E402

import make_map  # noqa: E402
from house import MAP_ORIGIN, PILLAR_MAX, ROOM_CENTER, WALL_H, YARD_Z  # noqa: E402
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


def expected_block(w, x, y, z):
    if (x, y, z) in w.blocks:
        return w.blocks[(x, y, z)]
    return dict(make_map.GROUND).get(y, 0), 0


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    world_dir = os.path.join(OUT, "world_soundhome")
    w, spawn, chunk_keys, regions = make_map.make_world(world_dir, MAP_ORIGIN)
    ox, oy, oz = MAP_ORIGIN
    ymax = max(y for _, y, _ in w.blocks) + 1

    # 1) anvil-parser 로 모든 블록 대조
    world = {}
    mismatch = []
    found_chunks = set()
    tiles = {}
    for rx, rz in regions:
        reg = anvil.Region.from_file(os.path.join(world_dir, "region", f"r.{rx}.{rz}.mca"))
        for lx in range(32):
            for lz in range(32):
                cx, cz = rx * 32 + lx, rz * 32 + lz
                try:
                    ch = anvil.Chunk.from_region(reg, cx, cz)
                except Exception:
                    continue
                found_chunks.add((cx, cz))
                for t in ch.tile_entities:
                    tiles[(t["x"].value, t["y"].value, t["z"].value)] = [
                        json.loads(t[f"Text{i}"].value)["text"] for i in range(1, 5)]
                for bx in range(16):
                    for bz in range(16):
                        for y in range(ymax + 1):
                            x, z = cx * 16 + bx, cz * 16 + bz
                            b = ch.get_block(bx, y, bz)
                            got = (b.id, b.data)
                            world[(x, y, z)] = got
                            if got != expected_block(w, x, y, z):
                                mismatch.append(((x, y, z), got, expected_block(w, x, y, z)))
    ok("청크 구성", found_chunks == set(chunk_keys), f"{len(found_chunks)}개, region {regions}")
    ok("anvil-parser: 모든 블록이 house.py 로 지은 것과 같음", not mismatch,
       f"{len(world)}칸 비교, 다른 칸 {len(mismatch)}개 {mismatch[:3]}")
    ok("anvil-parser: 표지판 글씨", tiles == w.signs,
       f"{len(tiles)}개, 예: {tiles.get((ox + 4, oy + WALL_H + 2, oz + 2))}")

    lvl = nbtlib.load(os.path.join(world_dir, "level.dat"))["Data"]
    ok("level.dat", int(lvl["DataVersion"]) == 1343 and str(lvl["generatorName"]) == "flat"
       and (int(lvl["SpawnX"]), int(lvl["SpawnY"]), int(lvl["SpawnZ"])) == spawn
       and str(lvl["GameRules"]["spawnRadius"]) == "0",
       f"1.12.2, flat, 스폰 {spawn}, 게임모드 {int(lvl['GameType'])}")
    ok("스폰 바로 아래가 전망대 바닥", world[(spawn[0], spawn[1] - 1, spawn[2])] == (98, 0)
       and world[(spawn[0], spawn[1], spawn[2])] == (0, 0))

    # 2) Amulet 으로 따로 읽기
    try:
        import amulet
    except ImportError:
        print("[SKIP] amulet-core 가 없어 Amulet 대조를 건너뜀")
    else:
        level = amulet.load_level(world_dir)
        names = {35: "wool", 89: "glowstone", 98: "stonebrick", 20: "glass", 5: "planks", 2: "grass",
                 63: "standing_sign", 0: "air", 7: "bedrock", 3: "dirt", 8: "wool"}
        checks, bad = 0, []
        for room, (cx, cz) in ROOM_CENTER.items():
            for (x, y, z) in [(ox + cx, oy, oz + cz), (ox + cx, oy + WALL_H, oz + cz), (ox + cx - 1, oy, oz + cz + 1),
                              (ox + cx, oy + WALL_H + 2, oz + cz - 2), (ox + cx, oy + WALL_H + 1, oz + cz)]:
                blk, _ = level.get_version_block(x, y, z, "minecraft:overworld", ("java", (1, 12, 2)))
                want = names[world[(x, y, z)][0]]
                checks += 1
                if want not in blk.base_name:
                    bad.append(((x, y, z), blk.base_name, want))
        for (x, y, z) in [(ox, oy + 1, oz), (ox + 16, oy + 4, oz + 16), (ox + 8, oy + 5, oz + 8), (ox + 1, oy, oz + 1),
                          (ox, oy, oz + YARD_Z + 1), spawn, (spawn[0], spawn[1] - 1, spawn[2])]:
            blk, _ = level.get_version_block(x, y, z, "minecraft:overworld", ("java", (1, 12, 2)))
            checks += 1
            if names[world[(x, y, z)][0]] not in blk.base_name:
                bad.append(((x, y, z), blk.base_name))
        root = level.level_wrapper.root_tag.compound.get_compound("Data")
        ok("Amulet: 핵심 블록", not bad, f"{checks}곳 확인, 다른 곳 {bad[:3]}")
        ok("Amulet: 월드 정보", level.level_wrapper.platform == "java" and level.level_wrapper.version == 1343
           and root.get_int("SpawnX").py_int == spawn[0], f"{level.level_wrapper.level_name}, java {level.level_wrapper.version}")
        level.close()

    # 3) mc_sound_twin.py 와 좌표가 맞는지 (mcpi 에뮬레이터 + 시험용 Mobius)
    fake = load_module("fake_mcpi_server", os.path.join(ROOT, "tests", "fake_mcpi_server.py"))
    mock = load_module("mock_mobius", os.path.join(ROOT, "tests", "mock_mobius.py"))
    fake.world.update(world)
    original = dict(fake.world)
    mc_port, mob_port = 4799, 7599
    threading.Thread(target=fake.Server(("127.0.0.1", mc_port), fake.Handler).serve_forever, daemon=True).start()
    threading.Thread(target=mock.ThreadingHTTPServer(("127.0.0.1", mob_port), mock.Handler).serve_forever,
                     daemon=True).start()
    mock.Handler.log_message = lambda *a: None
    base = f"http://127.0.0.1:{mob_port}"

    def post(path, ty, body):
        req = urllib.request.Request(base + path, data=json.dumps(body, ensure_ascii=False).encode(), method="POST",
                                     headers={"Content-Type": f"application/json;ty={ty}", "X-M2M-Origin": "STest",
                                              "X-M2M-RI": "t", "Accept": "application/json"})
        urllib.request.urlopen(req, timeout=3).read()

    post("/Mobius", 2, {"m2m:ae": {"rn": "SoundHome", "api": "t", "rr": True}})
    for c in ("sound", "alert", "stats"):
        post("/Mobius/SoundHome", 3, {"m2m:cnt": {"rn": c}})

    def alert(**kw):
        post("/Mobius/SoundHome/alert", 4, {"m2m:cin": {"con": kw}})

    counts = {k: 0 for k in SOUNDS}
    counts.update({"doorbell": 3, "fire_alarm": 1})
    post("/Mobius/SoundHome/stats", 4, {"m2m:cin": {"con": {"counts": counts, "unacked": 1}}})
    alert(state="active", sound="doorbell", level="important", room="entrance", stage=1, time="2026-12-07 10:00:00")

    twin_dir = os.path.join(OUT, "twin")          # 저장된 house_origin.json 이 없는 깨끗한 사본에서 실행
    os.makedirs(twin_dir)
    for f in ("mc_sound_twin.py", "house.py", "mobius_client.py", "sound_map.py"):
        shutil.copy(os.path.join(MC, f), twin_dir)
    log = open(os.path.join(OUT, "twin.log"), "w")
    twin = subprocess.Popen([sys.executable, "-u", "mc_sound_twin.py", "--mobius", base, "--mc-port", str(mc_port),
                             "--interval", "0.2"], cwd=twin_dir, stdout=log, stderr=subprocess.STDOUT)
    try:
        def blk(x, y, z):
            return fake.world.get((x, y, z), (0, 0))

        time.sleep(3)
        ent = ROOM_CENTER["entrance"]
        ok("초인종 알림 -> 맵의 현관 표시등(바닥, 천장)이 노랑",
           blk(ox + ent[0], oy, oz + ent[1]) == (35, 4) and blk(ox + ent[0], oy + WALL_H, oz + ent[1]) == (35, 4),
           f"({ox + ent[0]},{oy},{oz + ent[1]})")
        others = [r for r in ROOM_CENTER if r != "entrance"]
        ok("다른 방 표시등은 맵 그대로", all(blk(ox + ROOM_CENTER[r][0], oy, oz + ROOM_CENTER[r][1]) == (35, 0)
                                       and blk(ox + ROOM_CENTER[r][0], oy + WALL_H, oz + ROOM_CENTER[r][1]) == (89, 0)
                                       for r in others))
        bx = ox + list(SOUNDS).index("doorbell") * 2
        col = [blk(bx, oy + i, oz + YARD_Z)[0] for i in range(PILLAR_MAX)]
        ok("초인종 기둥 3칸 (표지판 바로 뒤)", col[:3] == [41, 41, 41] and col[3] == 0
           and blk(bx, oy, oz + YARD_Z + 1)[0] == 63, f"x={bx}, z={oz + YARD_Z}")

        alert(state="active", sound="fire_alarm", level="emergency", room="all", stage=2, time="2026-12-07 10:01:00")
        reds = set()
        for _ in range(12):
            time.sleep(0.25)
            reds.add(sum(blk(ox + cx, oy, oz + cz) == (35, 14) for cx, cz in ROOM_CENTER.values()))
        c = 8
        ok("화재경보 -> 네 방 모두 빨강 깜빡임", 4 in reds and 0 in reds, f"빨간 방 수 관측 {sorted(reds)}")
        ok("경보 2단계 -> 지붕 가운데 레드스톤 2칸",
           [blk(ox + c, oy + WALL_H + 2 + i, oz + c)[0] for i in range(3)] == [152, 152, 0])

        alert(state="acked", sound="fire_alarm", level="emergency", room="all", stage=2,
              time="2026-12-07 10:01:00", acked_time="2026-12-07 10:01:05")
        time.sleep(2)
        pillar_cols = {(ox + i * 2, oz + YARD_Z) for i in range(len(SOUNDS))}
        changed = [p for p in set(original) | set(fake.world)
                   if original.get(p, (0, 0)) != fake.world.get(p, (0, 0))]
        outside = [p for p in changed if (p[0], p[2]) not in pillar_cols]
        ok("확인 뒤 맵 복원: 바뀐 곳은 마당 기둥뿐", not outside,
           f"바뀐 칸 {len(changed)}개 (기둥 {len(changed) - len(outside)}), 기둥 밖 {outside[:3]}")
        ok("표지판 15개 그대로", all(fake.world.get(p) == original[p] for p in w.signs))
    finally:
        twin.terminate()
        twin.wait(timeout=5)
        log.close()
    ok("mc_sound_twin 이 맵 기준점을 자동으로 사용", "맵 파일(world_soundhome)의 기준점" in
       open(os.path.join(OUT, "twin.log"), encoding="utf-8").read())

    print(f"== 맵 시험 결과: PASS {sum(results)}, FAIL {len(results) - sum(results)} ==")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
