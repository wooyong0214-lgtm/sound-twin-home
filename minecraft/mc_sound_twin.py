"""Mobius 의 alert / stats 최신값을 읽어 Minecraft 디지털 트윈 하우스에 반영한다 (PC에서 실행).

실행 예)
  python3 mc_sound_twin.py                             # 맵(world_soundhome)의 집을 찾아서 시작
  python3 mc_sound_twin.py --build                     # 지금 월드의 플레이어 옆에 집을 짓고 시작
  python3 mc_sound_twin.py --origin 100 64 100         # 이미 지은 집 좌표로 시작
  python3 mc_sound_twin.py --dry-run                   # Minecraft 없이 동작 확인

필요한 것: Minecraft 서버 + mcpi 호환 플러그인(RaspberryJuice 등, 기본 포트 4711), Mobius.
"""

import argparse
import json
import os
import sys
import time

from house import MAP_ORIGIN, ROOM_CENTER, FakeMinecraft, House, map_origin_candidates, locate_map
from mobius_client import MobiusClient
# sound_map.py 는 raspberrypi/device/sound_map.py 와 같은 내용의 사본이다 (두 파일을 함께 고칠 것)
from sound_map import LEVEL_KO, ROOMS, SOUNDS

LEVEL_NO = {"emergency": 3, "important": 2, "life": 1}
STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "house_origin.json")


def parse_args():
    p = argparse.ArgumentParser(description="Sound Home Minecraft digital twin")
    p.add_argument("--mobius", default="http://127.0.0.1:7579")
    p.add_argument("--cse", default="Mobius")
    p.add_argument("--ae", default="SoundHome")
    p.add_argument("--mc-host", default="127.0.0.1")
    p.add_argument("--mc-port", type=int, default=4711)
    p.add_argument("--origin", type=int, nargs=3, metavar=("X", "Y", "Z"),
                   help="mcpi 좌표의 집 기준점. 없으면 저장된 좌표, --build 면 플레이어 옆, 그 밖에는 맵에서 찾음")
    p.add_argument("--build", action="store_true", help="시작할 때 집 모형을 새로 짓는다")
    p.add_argument("--interval", type=float, default=0.5, help="Mobius 조회 주기(초)")
    p.add_argument("--ascii-chat", action="store_true", help="채팅을 영어로 보낸다 (한글이 깨질 때)")
    p.add_argument("--dry-run", action="store_true", help="Minecraft 없이 실행")
    p.add_argument("--once", action="store_true", help="한 번만 조회하고 끝낸다 (시험용)")
    return p.parse_args()


class Twin:
    def __init__(self, mc, house, ascii_chat=False):
        self.mc = mc
        self.house = house
        self.ascii = ascii_chat
        self.alert = None
        self.alert_id = None
        self.stats_id = None
        self.blink = False

    def chat(self, ko, en):
        self.mc.postToChat(en if self.ascii else ko)

    # ---------------------------------------------------------- alert
    def on_alert(self, con):
        prev = self.alert or {}
        self.alert = con
        state = con.get("state")
        key = con.get("sound")
        info = SOUNDS.get(key, {})
        room = con.get("room")
        t = (con.get("time") or "")[-8:]

        if state == "active":
            level = con.get("level")
            same = prev.get("sound") == key and prev.get("time") == con.get("time")
            if same and con.get("stage", 1) != prev.get("stage", 1):
                self.chat(f"!! {con['stage']}단계 경보: {info.get('ko', key)} 확인이 필요합니다 (엄지 척으로 확인)",
                          f"!! STAGE {con['stage']}: {info.get('en', key)} - please acknowledge")
            elif not same:
                self.chat(f"[{ROOMS.get(room, room)}] {info.get('ko', key)} 감지 {t} ({LEVEL_KO.get(LEVEL_NO.get(level), level)})",
                          f"[{room}] {info.get('en', key)} detected {t} ({level})")
            self.house.set_all_lamps(None)
            if room == "all":
                self.house.set_all_lamps(level)
            elif room in ROOM_CENTER:
                self.house.set_lamp(room, level)
            self.house.set_stage(con.get("stage", 1) if level == "emergency" else 0)
            if level != "emergency":
                self.house.set_roof_alarm(False)
        elif state == "acked":
            if prev.get("state") == "active":
                self.chat(f"[{ROOMS.get(room, room)}] {info.get('ko', key)} 알림 확인됨 {(con.get('acked_time') or '')[-8:]}",
                          f"[{room}] {info.get('en', key)} acknowledged")
            self._all_off()
        else:
            self._all_off()

    def _all_off(self):
        self.house.set_all_lamps(None)
        self.house.set_roof_alarm(False)
        self.house.set_stage(0)

    def blink_step(self):
        """긴급 알림이 확인될 때까지 지붕 테두리와 표시등을 깜빡인다."""
        a = self.alert
        if not a or a.get("state") != "active" or a.get("level") != "emergency":
            return
        self.blink = not self.blink
        self.house.set_roof_alarm(self.blink)
        level = "emergency" if self.blink else None
        if a.get("room") == "all":
            self.house.set_all_lamps(level)
        elif a.get("room") in ROOM_CENTER:
            self.house.set_lamp(a["room"], level)

    # ---------------------------------------------------------- stats
    def on_stats(self, con):
        counts = con.get("counts", {})
        for i, (key, info) in enumerate(SOUNDS.items()):
            level = {3: "emergency", 2: "important", 1: "life"}[info["level"]]
            self.house.set_pillar(i, key, level, counts.get(key, 0))


def resolve_origin(args, mc):
    if args.origin:
        return tuple(args.origin)
    if not args.build and os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return tuple(json.load(f)["origin"])
    if not args.build:  # 집을 새로 짓지 않으면 맵 파일(world_soundhome)의 집을 찾는다
        if args.dry_run:
            return MAP_ORIGIN
        found = locate_map(mc)
        if found:
            mode, origin = found
            print(f"[TWIN] 맵의 집을 찾았습니다: RaspberryJuice 좌표 방식 {mode}, mcpi 좌표의 집 기준점 {origin} "
                  f"(게임 화면 좌표 {MAP_ORIGIN})")
            return origin
        cands = ", ".join(f"{m} {o}" for m, o in map_origin_candidates())
        sys.exit("[TWIN] 맵(world_soundhome)의 집을 찾지 못했습니다 (확인한 위치: " + cands + ").\n"
                 "       서버가 world_soundhome 맵을 열었는지 확인하거나, --build 로 지금 월드에 집을 짓거나, "
                 "--origin X Y Z 를 주세요.")
    try:
        p = mc.player.getTilePos()
    except Exception as e:  # 접속한 플레이어가 없으면 RaspberryJuice 가 위치를 돌려주지 못한다
        sys.exit(f"[TWIN] 플레이어 위치를 읽지 못했습니다({e}). 게임에 접속한 뒤 다시 실행하거나 --origin X Y Z 를 주세요.")
    return (p.x + 3, p.y, p.z + 3)


def main():
    args = parse_args()
    if args.dry_run:
        mc = FakeMinecraft()
    else:
        from mcpi.minecraft import Minecraft
        mc = Minecraft.create(args.mc_host, args.mc_port)

    origin = resolve_origin(args, mc)
    house = House(mc, origin)
    if args.build:
        house.build(list(SOUNDS))
        with open(STATE_FILE, "w") as f:
            json.dump({"origin": list(origin)}, f)
        mc.postToChat("Sound Home digital twin built at %d %d %d" % origin)
        mc.postToChat("NW: entrance  NE: living  SW: kitchen  SE: bedroom  / yard: sound counts")
    else:
        for room in ROOM_CENTER:
            house.set_lamp(room, None, force=True)

    mobius = MobiusClient(args.mobius, args.cse, args.ae)
    twin = Twin(mc, house, args.ascii_chat)
    print(f"[TWIN] origin={origin} mobius={args.mobius}/{args.cse}/{args.ae}")

    last_stats = 0.0
    while True:
        try:
            rid, con = mobius.latest("alert")
            if rid is not None and rid != twin.alert_id and isinstance(con, dict):
                twin.alert_id = rid
                print("[alert]", con)
                twin.on_alert(con)
            if time.time() - last_stats >= 2.0:
                last_stats = time.time()
                rid, con = mobius.latest("stats")
                if rid is not None and rid != twin.stats_id and isinstance(con, dict):
                    twin.stats_id = rid
                    print("[stats]", con)
                    twin.on_stats(con)
            twin.blink_step()
        except Exception as e:  # 네트워크가 잠깐 끊겨도 계속 돈다
            print("[TWIN] error:", e)
        if args.once:
            break
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
