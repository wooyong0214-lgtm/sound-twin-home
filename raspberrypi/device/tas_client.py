"""nCube-Thyme TAS 소켓 클라이언트.

facial_recognition.py 의 send_cin() 을 그대로 옮기고, 끊겼을 때 다시 접속하도록 보강했다.
Thyme(thyme_tas.js)은 '{"ctname": 컨테이너 이름, "con": 내용}<EOF>' 형식을 받아
Mobius 의 /Mobius/<AE>/<ctname> 아래에 contentInstance(cin)를 만든다.
"""

import json
import socket
import threading
import time


class TasClient:
    def __init__(self, host="127.0.0.1", port=3105, dry_run=False, gap=0.15):
        self.host = host
        self.port = port
        self.dry_run = dry_run
        # 한 소리에 sound, alert, stats 를 연달아 보내면 리소스브라우저가 그중 하나의 알림(notification)을
        # 놓치는 것을 실기기에서 확인해, 보낸 뒤 잠깐 쉰다.
        self.gap = gap
        self.sock = None
        self.lock = threading.Lock()

    def connect(self):
        if self.dry_run:
            return
        while True:
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.connect((self.host, self.port))
                self.sock = s
                print(f"[TAS] connected to {self.host}:{self.port}")
                return
            except OSError as e:
                print(f"[TAS] connect failed ({e}), nCube-Thyme 이 실행 중인지 확인. 2초 후 재시도")
                time.sleep(2)

    def send_cin(self, con_name, content):
        msg = json.dumps({"ctname": con_name, "con": content}, ensure_ascii=False) + "<EOF>"
        if self.dry_run:
            print(f"[DRY] {msg}")
            return
        with self.lock:
            for _ in range(2):
                try:
                    if self.sock is None:
                        self.connect()
                    self.sock.sendall(msg.encode("utf-8"))
                    print(f"send {msg} to {con_name}")
                    if self.gap:
                        time.sleep(self.gap)
                    return
                except OSError as e:
                    print(f"[TAS] send failed ({e}), reconnecting")
                    try:
                        self.sock.close()
                    except Exception:
                        pass
                    self.sock = None
