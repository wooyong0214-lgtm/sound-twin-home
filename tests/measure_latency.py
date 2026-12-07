"""알림 반영 지연 시간 측정: 디바이스가 TAS 로 알림을 보낸 순간부터 Minecraft 표시등이 바뀔 때까지.

실행 중인 Mobius 와 맵(world_soundhome)을 연 Minecraft 서버가 필요하다.
nCube-Thyme 과 mc_sound_twin.py 는 이 스크립트가 띄운다.

  python3 tests/measure_latency.py --mobius http://127.0.0.1:7579 --trials 10
"""

import argparse
import os
import socket
import statistics
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "minecraft"))
sys.path.insert(0, os.path.join(ROOT, "raspberrypi", "device"))

from mcpi.minecraft import Minecraft  # noqa: E402

from house import ROOM_CENTER, locate_map  # noqa: E402
from tas_client import TasClient  # noqa: E402


def wait_port(port, timeout):
    end = time.time() + timeout
    while time.time() < end:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                return True
        except OSError:
            time.sleep(0.5)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mobius", default="http://127.0.0.1:7579")
    ap.add_argument("--mc-host", default="127.0.0.1")
    ap.add_argument("--mc-port", type=int, default=4711)
    ap.add_argument("--trials", type=int, default=10)
    ap.add_argument("--interval", type=float, default=0.5, help="mc_sound_twin.py 의 Mobius 조회 주기")
    a = ap.parse_args()

    mc = Minecraft.create(a.mc_host, a.mc_port)
    found = locate_map(mc)
    if not found:
        sys.exit("맵의 집을 찾지 못했습니다")
    _, (ox, oy, oz) = found
    ex, ez = ROOM_CENTER["entrance"]
    lamp = (ox + ex, oy, oz + ez)

    logs = open(os.path.join(ROOT, "tests", "media", "latency_procs.log"), "w")
    procs = [subprocess.Popen(["node", "thyme.js"], cwd=os.path.join(ROOT, "raspberrypi", "nCube-Thyme"),
                              stdout=logs, stderr=subprocess.STDOUT)]
    try:
        if not wait_port(3105, 30):
            sys.exit("nCube-Thyme 이 뜨지 않았습니다")
        tas = TasClient("127.0.0.1", 3105)
        tas.connect()
        tas.send_cin("alert", {"state": "none"})
        procs.append(subprocess.Popen([sys.executable, "mc_sound_twin.py", "--mobius", a.mobius, "--mc-host", a.mc_host,
                                       "--mc-port", str(a.mc_port), "--interval", str(a.interval)],
                                      cwd=os.path.join(ROOT, "minecraft"), stdout=logs, stderr=subprocess.STDOUT))
        time.sleep(4)

        def measure(con, want):
            t0 = time.perf_counter()
            tas.send_cin("alert", con)
            while time.perf_counter() - t0 < 10:
                b = mc.getBlockWithData(*lamp)
                if (b.id, b.data) == want:
                    return time.perf_counter() - t0
                time.sleep(0.02)
            return None

        on, off = [], []
        for i in range(a.trials):
            stamp = f"2026-12-07 12:00:{i:02d}"
            on.append(measure({"state": "active", "sound": "doorbell", "level": "important", "room": "entrance",
                               "stage": 1, "time": stamp}, (35, 4)))
            time.sleep(0.5)
            off.append(measure({"state": "acked", "sound": "doorbell", "level": "important", "room": "entrance",
                                "stage": 1, "time": stamp, "acked_time": stamp}, (35, 0)))
            time.sleep(0.5)
        for name, xs in (("알림 표시 (active -> 노랑)", on), ("확인 처리 (acked -> 소등)", off)):
            ok = [x for x in xs if x is not None]
            print(f"{name}: {len(ok)}/{len(xs)}회 성공, 평균 {statistics.mean(ok):.2f}초, "
                  f"최소 {min(ok):.2f}초, 최대 {max(ok):.2f}초")
    finally:
        for p in procs:
            p.terminate()
        logs.close()


if __name__ == "__main__":
    main()
