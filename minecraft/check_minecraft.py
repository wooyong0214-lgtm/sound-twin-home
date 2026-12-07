"""Minecraft 환경 점검 스크립트: mcpi 접속, 채팅, 블록 쓰기/읽기, Mobius 조회.

  python3 check_minecraft.py --mc-host 127.0.0.1 --mobius http://127.0.0.1:7579

블록 점검은 기준 좌표(기본: 플레이어 머리 위 20칸, 플레이어가 없으면 0 200 0)에
빨간 양털을 놓고 다시 읽은 뒤 원래 블록으로 되돌린다.
FAIL 이 하나라도 있으면 종료 코드 1 을 돌려준다.
"""

import argparse
import hashlib
import os
import socket
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
results = []


def report(status, name, detail=""):
    results.append(status)
    print(f"[{status}] {name}" + (f" - {detail}" if detail else ""))


def check(name, fn, warn_only=False):
    try:
        report("PASS", name, fn() or "")
        return True
    except Exception as e:
        report("WARN" if warn_only else "FAIL", name, f"{type(e).__name__}: {e}")
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mc-host", default="127.0.0.1")
    ap.add_argument("--mc-port", type=int, default=4711)
    ap.add_argument("--mobius", default="http://127.0.0.1:7579")
    ap.add_argument("--at", type=int, nargs=3, metavar=("X", "Y", "Z"), help="블록 점검 좌표")
    ap.add_argument("--skip-mobius", action="store_true")
    a = ap.parse_args()
    print("== Minecraft 환경 점검 ==")

    def libs():
        import mcpi  # noqa: F401
        import requests
        return f"mcpi, requests {requests.__version__}"

    check("파이썬 패키지 (mcpi, requests)", libs)

    def same_map():
        pi_copy = os.path.join(HERE, "..", "raspberrypi", "device", "sound_map.py")
        if not os.path.exists(pi_copy):
            return "라즈베리파이 폴더가 없어 비교 생략"
        h = [hashlib.sha256(open(p, "rb").read()).hexdigest()
             for p in (os.path.join(HERE, "sound_map.py"), pi_copy)]
        if h[0] != h[1]:
            raise RuntimeError("minecraft/sound_map.py 와 raspberrypi/device/sound_map.py 내용이 다름")
        return "라즈베리파이 쪽 매핑표와 같음"

    check("sound_map.py 사본 일치", same_map)

    def port():
        with socket.create_connection((a.mc_host, a.mc_port), timeout=3):
            pass
        return f"{a.mc_host}:{a.mc_port} 열림"

    if not check("mcpi 포트 (RaspberryJuice 등 플러그인)", port):
        print("  Minecraft 서버와 mcpi 플러그인이 켜져 있는지, 포트가 맞는지 확인하세요.")
    else:
        from mcpi.minecraft import Minecraft
        mc = Minecraft.create(a.mc_host, a.mc_port)
        check("채팅 보내기", lambda: (mc.postToChat("[Sound Home] check_minecraft.py 점검 중"), "postToChat OK")[1])

        def map_check():
            from house import MAP_ORIGIN, locate_map
            found = locate_map(mc)
            if not found:
                raise RuntimeError("맵의 집이 보이지 않음 (서버가 world_soundhome 을 열지 않았거나 --build 방식으로 쓰는 중)")
            mode, origin = found
            return f"RaspberryJuice 좌표 방식 {mode}, mcpi 좌표의 집 기준점 {origin} (게임 화면 좌표 {MAP_ORIGIN})"

        check("맵(world_soundhome)의 집 찾기", map_check, warn_only=True)

        target = {}

        def player():
            p = mc.player.getTilePos()
            target["pos"] = (p.x, p.y + 20, p.z)
            return f"플레이어 위치 {p.x} {p.y} {p.z}"

        check("플레이어 위치 (접속한 플레이어 필요)", player, warn_only=True)
        x, y, z = a.at or target.get("pos") or (0, 200, 0)

        def block():
            before = mc.getBlockWithData(x, y, z)
            mc.setBlock(x, y, z, 35, 14)
            got = mc.getBlockWithData(x, y, z)
            mc.setBlock(x, y, z, before.id, before.data)
            if (got.id, got.data) != (35, 14):
                raise RuntimeError(f"({x},{y},{z}) 에 양털(35:14)을 놓았는데 {got.id}:{got.data} 로 읽힘")
            return f"({x},{y},{z}) 쓰기/읽기/복원 OK"

        check("블록 쓰기와 읽기", block)

    if not a.skip_mobius:
        def mobius():
            from mobius_client import MobiusClient
            rid, con = MobiusClient(a.mobius).latest("alert")
            return f"alert 최신값 {con}" if rid else "alert 컨테이너에 아직 데이터 없음"
        check("Mobius alert 조회", mobius)

    fails = results.count("FAIL")
    print(f"== 결과: PASS {results.count('PASS')}, WARN {results.count('WARN')}, FAIL {fails} ==")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
