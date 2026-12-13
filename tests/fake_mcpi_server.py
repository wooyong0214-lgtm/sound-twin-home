"""mcpi(RaspberryJuice) 통신 규약을 흉내 내는 시험용 서버. 실제 Minecraft 서버가 아니다.

RaspberryJuice 가 4711 포트에서 받는 한 줄짜리 명령("world.setBlock(1,2,3,35,14)\\n" 등)을
그대로 받아 메모리 속 월드에 기록하고, 조회 명령에는 RaspberryJuice 와 같은 형식으로 답한다.
mcpi 라이브러리와 minecraft/ 코드가 올바른 명령을 보내는지 확인하는 데만 쓴다.

  python3 tests/fake_mcpi_server.py --port 4711 [--no-player] [--log chat.log]
      [--spawn X Y Z]   RaspberryJuice 의 RELATIVE 좌표 방식 흉내 (스폰 지점이 mcpi 의 0,0,0)
      [--world 폴더]    Minecraft 1.21 월드(맵) 파일의 블록을 미리 불러온다
"""

import argparse
import socketserver
import threading

world = {}
chat = []
lock = threading.Lock()
OPTS = {"player": (0, 64, 0), "log": None, "spawn": (0, 0, 0)}


def to_abs(x, y, z):
    sx, sy, sz = OPTS["spawn"]
    return x + sx, y + sy, z + sz


def ints(args):
    return [int(float(a)) for a in args]


def handle(cmd, args):
    """명령 하나를 처리하고, 응답이 필요한 명령이면 응답 문자열을 돌려준다."""
    with lock:
        if cmd == "world.setBlock":
            x, y, z, b, *d = ints(args)
            world[to_abs(x, y, z)] = (b, d[0] if d else 0)
        elif cmd == "world.setBlocks":
            x0, y0, z0, x1, y1, z1, b, *d = ints(args)
            x0, y0, z0 = to_abs(x0, y0, z0)
            x1, y1, z1 = to_abs(x1, y1, z1)
            data = d[0] if d else 0
            for x in range(min(x0, x1), max(x0, x1) + 1):
                for y in range(min(y0, y1), max(y0, y1) + 1):
                    for z in range(min(z0, z1), max(z0, z1) + 1):
                        world[(x, y, z)] = (b, data)
        elif cmd == "world.getBlock":
            return str(world.get(to_abs(*ints(args)), (0, 0))[0])
        elif cmd == "world.getBlockWithData":
            b, d = world.get(to_abs(*ints(args)), (0, 0))
            return f"{b},{d}"
        elif cmd == "world.getHeight":
            x, _, z = to_abs(ints(args)[0], 0, ints(args)[1])
            ys = [y for (bx, y, bz), (b, _) in world.items() if bx == x and bz == z and b != 0]
            return str((max(ys) if ys else 0) - OPTS["spawn"][1])
        elif cmd in ("player.getTile", "player.getPos"):
            if OPTS["player"] is None:
                return "Fail"
            return ",".join(str(v - s) for v, s in zip(OPTS["player"], OPTS["spawn"]))
        elif cmd == "chat.post":
            msg = ",".join(args)
            chat.append(msg)
            print("[chat]", msg, flush=True)
            if OPTS["log"]:
                with open(OPTS["log"], "a", encoding="utf-8") as f:
                    f.write(msg + "\n")
    return None


# Minecraft 1.21 블록 이름 -> mcpi 옛 번호 (RaspberryJuice 가 1.21 에서 돌려주는 값과 같게)
LEGACY = {"minecraft:air": (0, 0), "minecraft:grass_block": (2, 0), "minecraft:dirt": (3, 0), "minecraft:oak_planks": (5, 0),
          "minecraft:bedrock": (7, 0), "minecraft:glass": (20, 0), "minecraft:gold_block": (41, 0),
          "minecraft:glowstone": (89, 0), "minecraft:stone_bricks": (98, 0), "minecraft:emerald_block": (133, 0),
          "minecraft:redstone_block": (152, 0)}
WOOL = ["white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray",
        "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black"]


def load_world(path, x0, x1, y0, y1, z0, z1):
    """월드 파일의 상자 범위 블록을 world 에 불러온다 (minecraft/mcworld.py 사용)."""
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "minecraft"))
    from mcworld import World
    wf = World(path)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            for y in range(y0, y1 + 1):
                name, props = wf.block(x, y, z)
                if name.endswith("_wool"):
                    val = (35, WOOL.index(name[len("minecraft:"):-len("_wool")]))
                elif name == "minecraft:oak_sign":
                    val = (63, int(props.get("rotation", 0)))
                else:
                    val = LEGACY.get(name, (1, 0))
                if val != (0, 0):
                    world[(x, y, z)] = val


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        try:
            self._serve()
        except (ConnectionResetError, ConnectionAbortedError):
            pass        # Windows 는 클라이언트가 끊으면 EOF 대신 이 예외를 낸다

    def _serve(self):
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
    ap.add_argument("--spawn", type=int, nargs=3, default=None, help="RELATIVE 좌표 방식의 기준(월드 스폰)")
    ap.add_argument("--world", default=None, help="미리 불러올 Minecraft 1.21 월드 폴더")
    ap.add_argument("--area", type=int, nargs=6, default=[20, 60, -64, -40, 10, 60],
                    metavar=("X0", "X1", "Y0", "Y1", "Z0", "Z1"), help="--world 에서 불러올 범위")
    a = ap.parse_args()
    OPTS["player"] = None if a.no_player else tuple(a.player)
    OPTS["log"] = a.log
    if a.spawn:
        OPTS["spawn"] = tuple(a.spawn)
    if a.world:
        load_world(a.world, *a.area)
        print(f"[fake-mcpi] {a.world} 에서 블록 {len(world)}개를 불러옴", flush=True)
    print(f"[fake-mcpi] listening on :{a.port} (실제 Minecraft 아님)", flush=True)
    Server(("127.0.0.1", a.port), Handler).serve_forever()
