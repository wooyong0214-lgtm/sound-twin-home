"""시험용 최소 Mobius 대역 서버 (실제 Mobius 가 없을 때 연결 확인용).

nCube-Thyme 의 AE/컨테이너/cin 생성, Minecraft 프로그램과 freeboard 의 /la 조회만 흉내 낸다.
실제 시연은 반드시 Mobius 서버와 리소스브라우저로 한다.

  python3 tests/mock_mobius.py --port 7579
"""

import argparse
import json
import re
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

store = {}   # path -> {"ty": int, "res": dict, "cins": [..]}


def ts():
    return time.strftime("%Y%m%dT%H%M%S")


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, rsc, body=None):
        data = json.dumps(body or {}, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("X-M2M-RSC", str(rsc))
        self.send_header("X-M2M-RI", self.headers.get("X-M2M-RI", ""))
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Expose-Headers", "*")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *a):
        print("[mock]", self.command, self.path, "->", a[1] if len(a) > 1 else "")

    def do_OPTIONS(self):
        self._send(200, 2000)

    def do_POST(self):
        path = self.path.split("?")[0].rstrip("/")
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n) or b"{}")
        m = re.search(r"ty=(\d+)", self.headers.get("Content-Type", ""))
        ty = int(m.group(1)) if m else 0
        key, res = next(iter(body.items()))
        rn = res.get("rn") or ("4-" + uuid.uuid4().hex[:10])
        child = f"{path}/{rn}"
        if ty == 4:
            res.update({"ri": child, "rn": rn, "ct": ts(), "pi": path})
            store.setdefault(path, {"ty": 3, "res": {}, "cins": []})["cins"].append(res)
            print("[mock] cin", path, res.get("con"))
            return self._send(201, 2001, {key: res})
        if child in store:
            return self._send(409, 4105, {"m2m:dbg": "resource already exists"})
        if ty == 2:
            res["aei"] = self.headers.get("X-M2M-Origin", "S" + rn)
        res.update({"ri": child, "rn": rn, "ct": ts(), "pi": path})
        store[child] = {"ty": ty, "res": res, "key": key, "cins": []}
        return self._send(201, 2001, {key: res})

    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/")
        if path.endswith("/la"):
            node = store.get(path[:-3])
            if not node or not node["cins"]:
                return self._send(404, 4004, {"m2m:dbg": "resource does not exist"})
            return self._send(200, 2000, {"m2m:cin": node["cins"][-1]})
        node = store.get(path)
        if not node:
            return self._send(404, 4004, {"m2m:dbg": "resource does not exist"})
        return self._send(200, 2000, {node["key"]: node["res"]})

    def do_DELETE(self):
        path = self.path.split("?")[0].rstrip("/")
        if store.pop(path, None) is None:
            return self._send(404, 4004, {"m2m:dbg": "resource does not exist"})
        return self._send(200, 2002, {})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=7579)
    a = ap.parse_args()
    print(f"[mock] Mobius stand-in on :{a.port}")
    ThreadingHTTPServer(("0.0.0.0", a.port), Handler).serve_forever()
