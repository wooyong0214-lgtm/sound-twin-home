"""전체 연동 시험.

실행 중인 Mobius 에 대해 다음을 차례로 띄우고 결과를 확인한다.
  1) mcpi 서버: 기본은 tests/fake_mcpi_server.py (실제 Minecraft 아님), --real-mc 면 이미 켠 실제 서버 사용
  2) raspberrypi/nCube-Thyme (node thyme.js)
  3) minecraft/mc_sound_twin.py --build
  4) 시나리오 A: 디바이스에 유리 깨짐 실제 녹음 + 엄지 척 영상 -> 긴급 알림 후 확인 처리
  5) 시나리오 B: 디바이스에 노크 실제 녹음 -> 현관 중요 알림
  6) 시나리오 C: 화재경보(시뮬레이션 입력)를 확인하지 않음 -> 경보 단계 상향 -> 콘솔 확인
  7) Mobius 저장값, Minecraft 블록(mcpi 로 다시 읽기), 채팅 기록 확인

  python3 tests/make_test_media.py
  python3 tests/run_e2e.py --mobius http://127.0.0.1:7579 --pi-python <라즈베리파이용 파이썬> --mc-python <minecraft용 파이썬>
"""

import argparse
import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEDIA = os.path.join(ROOT, "tests", "media")
ORIGIN = (100, 64, 100)
results = []


def ok(name, cond, detail=""):
    results.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""), flush=True)


def wait_port(host, port, timeout):
    end = time.time() + timeout
    while time.time() < end:
        try:
            with socket.create_connection((host, port), timeout=1):
                return True
        except OSError:
            time.sleep(0.5)
    return False


def latest(mobius, cnt):
    req = urllib.request.Request(f"{mobius}/Mobius/SoundHome/{cnt}/la", headers={
        "Accept": "application/json", "X-M2M-RI": "e2e", "X-M2M-Origin": "SE2E"})
    with urllib.request.urlopen(req, timeout=3) as r:
        return json.load(r)["m2m:cin"]["con"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mobius", default="http://127.0.0.1:7579")
    ap.add_argument("--pi-python", default=sys.executable)
    ap.add_argument("--mc-python", default=sys.executable)
    ap.add_argument("--mc-host", default="127.0.0.1")
    ap.add_argument("--mc-port", type=int, default=4711)
    ap.add_argument("--real-mc", action="store_true", help="이미 켜 둔 실제 Minecraft 서버를 쓴다")
    a = ap.parse_args()

    for f in ("glass.wav", "knock.wav", "gesture_ack.avi"):
        if not os.path.exists(os.path.join(MEDIA, f)):
            sys.exit(f"{f} 없음: 먼저 python3 tests/make_test_media.py 를 실행하세요")

    sys.path.insert(0, os.path.join(ROOT, "minecraft"))
    from mcpi.minecraft import Minecraft

    procs = []
    tmp = os.path.join(MEDIA, "e2e_logs", time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(tmp, exist_ok=True)
    chat_log = os.path.join(tmp, "chat.log")
    stats_file = os.path.join(tmp, "stats.json")

    def start(cmd, cwd, name):
        log = open(os.path.join(tmp, name + ".log"), "w")
        p = subprocess.Popen(cmd, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        procs.append(p)
        return p

    try:
        # 1) mcpi 서버
        if not a.real_mc:
            start([sys.executable, os.path.join(ROOT, "tests", "fake_mcpi_server.py"), "--port", str(a.mc_port),
                   "--log", chat_log], ROOT, "fake_mcpi")
        ok("mcpi 서버 접속", wait_port(a.mc_host, a.mc_port, 10), f"{a.mc_host}:{a.mc_port}"
           + (" (실제 서버)" if a.real_mc else " (통신 규약 에뮬레이터)"))

        # 2) nCube-Thyme
        start(["node", "thyme.js"], os.path.join(ROOT, "raspberrypi", "nCube-Thyme"), "thyme")
        ok("nCube-Thyme 기동 (TAS 3105)", wait_port("127.0.0.1", 3105, 30))

        # 3) Minecraft 디지털 트윈
        start([a.mc_python, "mc_sound_twin.py", "--mobius", a.mobius, "--mc-host", a.mc_host,
               "--mc-port", str(a.mc_port), "--build", "--origin", *map(str, ORIGIN), "--interval", "0.3"],
              os.path.join(ROOT, "minecraft"), "twin")
        mc = Minecraft.create(a.mc_host, a.mc_port)
        ox, oy, oz = ORIGIN

        def floor_color(cx, cz):
            b = mc.getBlockWithData(ox + cx, oy, oz + cz)
            return (b.id, b.data)

        def built():
            return (mc.getBlock(ox + 1, oy, oz + 1) == 5 and mc.getBlock(ox, oy + 1, oz) == 98
                    and mc.getBlock(ox + 8, oy + 5, oz + 8) == 20)

        end = time.time() + 15
        while time.time() < end and not built():
            time.sleep(0.5)
        ok("집 모형 짓기", built(), "나무 바닥, 석재 벽돌 외벽, 유리 지붕")
        time.sleep(1.0)

        # 거실 표시판 색을 계속 기록한다 (유리 깨짐은 거실에 표시)
        seen = []
        stop = threading.Event()

        def sampler():
            m = Minecraft.create(a.mc_host, a.mc_port)
            while not stop.is_set():
                b = m.getBlockWithData(ox + 12, oy, oz + 4)
                if not seen or seen[-1] != b.data:
                    seen.append(b.data)
                time.sleep(0.15)

        threading.Thread(target=sampler, daemon=True).start()

        dev = os.path.join(ROOT, "raspberrypi", "device")
        common = ["--stats-file", stats_file, "--reset-stats"]

        # 4) 시나리오 A: 유리 깨짐(긴급) -> 엄지 척으로 확인
        p = subprocess.run([a.pi_python, "-u", "sound_alert.py", "--wav", os.path.join(MEDIA, "glass.wav"),
                            "--camera", os.path.join(MEDIA, "gesture_ack.avi"), "--no-window", *common],
                           cwd=dev, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
        open(os.path.join(tmp, "device_A.log"), "w").write(p.stdout + p.stderr)
        sent = [l for l in p.stdout.splitlines() if l.startswith("send ")]
        ok("A: 디바이스가 유리 깨짐을 인식해 전송", any('"sound": "glass_break"' in l for l in sent))
        ok("A: Thumb_Up 제스처로 확인 처리", "[GESTURE] Thumb_Up" in p.stdout)
        time.sleep(1.5)
        alert = latest(a.mobius, "alert")
        ok("A: Mobius alert = acked glass_break", alert.get("state") == "acked" and alert.get("sound") == "glass_break",
           json.dumps(alert, ensure_ascii=False)[:120])
        ok("A: Minecraft 거실 표시등 빨강(깜빡임) -> 소등", 14 in seen and seen[-1] == 0,
           f"관측한 양털 색 순서 {seen}")
        ok("A: 마당 유리 깨짐 기둥 (레드스톤 블록)", mc.getBlock(ox + 2, oy, oz + 19) == 152)

        # 5) 시나리오 B: 노크(중요) -> 현관 노랑
        cmd = [a.pi_python, "-u", "sound_alert.py", "--wav", os.path.join(MEDIA, "knock.wav"), "--no-camera",
               "--stats-file", stats_file]
        p = subprocess.Popen(cmd, cwd=dev, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                             stdin=subprocess.DEVNULL)
        time.sleep(7)
        p.terminate()
        out = p.communicate(timeout=10)[0]
        open(os.path.join(tmp, "device_B.log"), "w").write(out)
        time.sleep(1.5)
        alert = latest(a.mobius, "alert")
        stats = latest(a.mobius, "stats")
        snd = latest(a.mobius, "sound")
        ok("B: Mobius alert = active knock @ entrance",
           alert.get("state") == "active" and alert.get("sound") == "knock" and alert.get("room") == "entrance")
        ok("B: Mobius sound 최신값 = knock", snd.get("sound") == "knock", f"score {snd.get('score')}")
        ok("B: 누적 횟수가 재시작 뒤에도 이어짐", stats["counts"].get("glass_break", 0) >= 1 and
           stats["counts"].get("knock", 0) >= 1, json.dumps(stats["counts"]))
        ok("B: Minecraft 현관 표시등 노랑", floor_color(4, 4) == (35, 4))
        ok("B: 다른 방 표시등 꺼짐", floor_color(12, 4) == (35, 0) and floor_color(4, 12) == (35, 0))
        ok("B: 마당 노크 기둥 (금 블록)", mc.getBlock(ox + 6, oy, oz + 19) == 41)
        stop.set()

        # 6) 시나리오 C: 화재경보를 확인하지 않으면 경보 단계가 오른다 (상향 간격 3초로 줄여 시험)
        p = subprocess.Popen([a.pi_python, "-u", "sound_alert.py", "--simulate", "--no-camera",
                              "--escalate-after", "3", "--stats-file", stats_file],
                             cwd=dev, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True)
        time.sleep(1.5)
        p.stdin.write("fire_alarm\n")
        p.stdin.flush()
        time.sleep(8)
        alert = latest(a.mobius, "alert")
        stage_blocks = sum(mc.getBlock(ox + 8, oy + 6 + i, oz + 8) == 152 for i in range(3))
        ok("C: Mobius alert = fire_alarm, 집 전체, 단계 상향",
           alert.get("sound") == "fire_alarm" and alert.get("room") == "all" and alert.get("stage", 1) >= 2,
           f"stage {alert.get('stage')}")
        ok("C: Minecraft 지붕 위 경보 단계 블록", stage_blocks >= 2, f"레드스톤 블록 {stage_blocks}개")
        p.stdin.write("ack\n")
        p.stdin.flush()
        time.sleep(2)
        p.stdin.write("quit\n")
        p.stdin.flush()
        out = p.communicate(timeout=10)[0]
        open(os.path.join(tmp, "device_C.log"), "w").write(out)
        time.sleep(1.0)
        alert = latest(a.mobius, "alert")
        ok("C: 콘솔 확인 후 acked, 표시등과 단계 블록 정리",
           alert.get("state") == "acked" and floor_color(4, 12) == (35, 0)
           and mc.getBlock(ox + 8, oy + 6, oz + 8) == 0)

        if not a.real_mc:
            chat = open(chat_log, encoding="utf-8").read()
            ok("채팅: 유리 깨짐 감지 / 확인 / 노크 감지 / 단계 상향",
               "유리 깨짐 감지" in chat and "알림 확인됨" in chat and "[현관] 노크 감지" in chat
               and "2단계 경보: 화재경보" in chat,
               " | ".join(chat.splitlines()[-6:]))
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
        print("로그:", tmp)

    print(f"== E2E 결과: PASS {sum(results)}, FAIL {len(results) - sum(results)} ==")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
