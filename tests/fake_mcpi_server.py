"""mcpi(RaspberryJuice) 통신 규약을 흉내 내는 시험용 서버. 실제 Minecraft 서버가 아니다.

RaspberryJuice 가 4711 포트에서 받는 한 줄짜리 명령("world.setBlock(1,2,3,35,14)\\n" 등)을
그대로 받아 메모리 속 월드에 기록하고, 조회 명령에는 RaspberryJuice 와 같은 형식으로 답한다.
mcpi 라이브러리와 minecraft/ 코드가 올바른 명령을 보내는지 확인하는 데만 쓴다.

  python3 tests/fake_mcpi_server.py --port 4711 [--no-player] [--log chat.log]
"""

import argparse
import socketserver
import threading

world = {}
chat = []
lock = threading.Lock()
OPTS = {"player": (0, 64, 0), "log": None}


def ints(args):
    return [int(float(a)) for a in args]


def handle(cmd, args):
    """명령 하나를 처리하고, 응답이 필요한 명령이면 응답 문자열을 돌려준다."""
    with lock:
        if cmd == "world.setBlock":
            x, y, z, b, *d = ints(args)
            world[(x, y, z)] = (b, d[0] if d else 0)
        elif cmd == "world.setBlocks":
            x0, y0, z0, x1, y1, z1, b, *d = ints(args)
            data = d[0] if d else 0
            for x in range(min(x0, x1), max(x0, x1) + 1):
                for y in range(min(y0, y1), max(y0, y1) + 1):
                    for z in range(min(z0, z1), max(z0, z1) + 1):
                        world[(x, y, z)] = (b, data)
        elif cmd == "world.getBlock":
            return str(world.get(tuple(ints(args)), (0, 0))[0])
        elif cmd == "world.getBlockWithData":
            b, d = world.get(tuple(ints(args)), (0, 0))
            return f"{b},{d}"
        elif cmd == "world.getHeight":
            x, z = ints(args)
            ys = [y for (bx, y, bz), (b, _) in world.items() if bx == x and bz == z and b != 0]
            return str(max(ys) if ys else 0)
        elif cmd in ("player.getTile", "player.getPos"):
            if OPTS["player"] is None:
                return "Fail"
            return ",".join(str(v) for v in OPTS["player"])
        elif cmd == "chat.post":
            msg = ",".join(args)
            chat.append(msg)
            print("[chat]", msg, flush=True)
            if OPTS["log"]:
                with open(OPTS["log"], "a", encoding="utf-8") as f:
                    f.write(msg + "\n")
    return None


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        for raw in self.rfile:
            line = raw.decode("utf-8", errors="replace").rstrip("\n")
            if "(" not in line or not line.endswith(")"):
                continue
            cmd, rest = line.split("(", 1)
            args = rest[:-1].split(",") if rest[:-1] else []
            reply = handle(cmd, args)
            if reply is not None:
                self.wfile.write((reply + "\n").encode("utf-8"))
                self.wfile.flush()


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=4711)
    ap.add_argument("--no-player", action="store_true", help="접속한 플레이어가 없는 상황을 흉내 낸다")
    ap.add_argument("--player", type=int, nargs=3, default=[0, 64, 0])
    ap.add_argument("--log", default=None, help="채팅 내용을 기록할 파일")
    a = ap.parse_args()
    OPTS["player"] = None if a.no_player else tuple(a.player)
    OPTS["log"] = a.log
    print(f"[fake-mcpi] listening on :{a.port} (실제 Minecraft 아님)", flush=True)
    Server(("127.0.0.1", a.port), Handler).serve_forever()
