"""소리 판정과 알림 상태 관리 (카메라, 마이크, 네트워크와 무관한 순수 로직).

- 긴급: 신뢰도 emergency_thr 이상이 한 번만 나와도 알림
- 중요/생활: 최근 window 회 분류 중 need 회 이상 신뢰도 normal_thr 이상이면 알림
  (노크처럼 1초 안에 끝나는 소리를 위해, 한 번이라도 strong_thr 이상이면 바로 알림)
- 매핑표의 sustained_classes(화재경보의 Alarm)는 최근 sustain_window 회 중 sustain_need 회 이상
  sustain_thr 이상일 때만 알림 (초인종, 전화벨에 잠깐 섞여 나오는 Alarm 을 거르기 위함)
- 같은 소리는 cooldown 초 동안 다시 알리지 않음
- 알림 상태: none -> active -> acked
- 긴급 알림이 escalate_after 초 동안 확인되지 않으면 경보 단계(stage)를 올림 (최대 3)
- Thumb_Up 제스처가 ack_hold 초 이상 유지되면 알림 확인 처리

결과는 emit(container_name, content_dict) 로 내보낸다.
container_name 은 nCube-Thyme conf.js 의 컨테이너 이름(sound, alert, stats)과 같다.
"""

import time
from collections import defaultdict, deque

from sound_map import (CLASS_TO_KEY, EMERGENCY, LEVEL_KO, LEVEL_NAME, ROOMS,
                       SOUNDS, SUSTAINED_TO_KEY)

MAX_STAGE = 3


def now_str(ts):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))


class AlertLogic:
    def __init__(self, emit, emergency_thr=0.4, normal_thr=0.5, strong_thr=0.7, window=3, need=2,
                 cooldown=10.0, escalate_after=30.0, ack_hold=1.0, counts=None,
                 sustain_thr=0.25, sustain_window=5, sustain_need=4):
        self.emit = emit
        self.sustain_thr = sustain_thr
        self.sustain_need = sustain_need
        self.sust_hist = defaultdict(lambda: deque(maxlen=sustain_window))
        self.emergency_thr = emergency_thr
        self.normal_thr = normal_thr
        self.strong_thr = strong_thr
        self.need = need
        self.cooldown = cooldown
        self.escalate_after = escalate_after
        self.ack_hold = ack_hold

        self.hist = defaultdict(lambda: deque(maxlen=window))
        self.last_fired = {}
        self.counts = {key: 0 for key in SOUNDS}
        if counts:  # 오늘 이미 쌓인 횟수에서 이어서 센다
            self.counts.update({k: int(v) for k, v in counts.items() if k in self.counts})
        self.unacked = 0
        self.active = None          # 현재 알림 (dict) 또는 None
        self.thumb_since = None
        self.last_gesture = "None"

    # ---------- 시작 ----------
    def start(self, now=None):
        """시작할 때 alert, stats 컨테이너를 초기 상태로 올린다."""
        now = time.time() if now is None else now
        self.emit("alert", {"state": "none", "time": now_str(now)})
        self._emit_stats(now)

    # ---------- 소리 ----------
    def update_sound(self, categories, now=None):
        """categories: [(yamnet_class_name, score), ...] 한 번의 분류(약 0.975초) 결과."""
        now = time.time() if now is None else now

        best = {}  # 소리 key -> 이번 분류에서의 최고 점수
        for name, score in categories:
            key = CLASS_TO_KEY.get(name)
            if key is not None and score > best.get(key, 0.0):
                best[key] = score
        sust = {}  # 소리 key -> 이어져야 인정하는 클래스의 이번 최고 점수
        for name, score in categories:
            key = SUSTAINED_TO_KEY.get(name)
            if key is not None and score > sust.get(key, 0.0):
                sust[key] = score

        fired = []
        for key, info in SOUNDS.items():
            score = best.get(key, 0.0)
            sustained = False
            if info.get("sustained_classes"):
                s = sust.get(key, 0.0)
                self.sust_hist[key].append(s >= self.sustain_thr)
                if sum(self.sust_hist[key]) >= self.sustain_need:
                    sustained = True
                    score = max(score, s)
            if info["level"] == EMERGENCY:
                hit = score >= self.emergency_thr
                triggered = hit or sustained
            else:
                hit = score >= self.normal_thr
                self.hist[key].append(hit)
                triggered = sum(self.hist[key]) >= self.need or score >= self.strong_thr

            if not triggered:
                continue
            if now - self.last_fired.get(key, -1e9) < self.cooldown:
                continue
            self.last_fired[key] = now
            self.hist[key].clear()
            self.sust_hist[key].clear()
            self._fire(key, score, now)
            fired.append(key)
        return fired

    def _fire(self, key, score, now):
        info = SOUNDS[key]
        self.counts[key] += 1
        self.emit("sound", {
            "sound": key,
            "label": info["ko"],
            "level": LEVEL_NAME[info["level"]],
            "score": round(float(score), 3),
            "room": info["room"],
            "time": now_str(now),
        })

        # 더 높거나 같은 등급이면 현재 알림을 새 알림으로 바꾼다.
        if (self.active is None or self.active["state"] != "active"
                or info["level"] >= self.active["level_no"]):
            if self.active is not None and self.active["state"] == "active":
                self.unacked += 1  # 확인되지 않은 채 밀려난 알림
            self.active = {
                "state": "active",
                "sound": key,
                "label": info["ko"],
                "level": LEVEL_NAME[info["level"]],
                "level_ko": LEVEL_KO[info["level"]],
                "level_no": info["level"],
                "room": info["room"],
                "room_ko": ROOMS[info["room"]],
                "stage": 1,
                "time": now_str(now),
                "acked_time": None,
                "_since": now,
            }
            self._emit_alert()
        else:
            self.unacked += 1  # 더 높은 등급 알림이 떠 있어 화면에는 표시하지 않음
        self._emit_stats(now)

    # ---------- 제스처 ----------
    def update_gesture(self, gesture_name, now=None):
        now = time.time() if now is None else now
        self.last_gesture = gesture_name or "None"
        if gesture_name == "Thumb_Up":
            if self.thumb_since is None:
                self.thumb_since = now
            elif now - self.thumb_since >= self.ack_hold:
                self.thumb_since = None
                return self.ack(now)
        else:
            self.thumb_since = None
        return False

    def ack(self, now=None):
        now = time.time() if now is None else now
        if self.active is None or self.active["state"] != "active":
            return False
        self.active["state"] = "acked"
        self.active["acked_time"] = now_str(now)
        self._emit_alert()
        self._emit_stats(now)
        return True

    # ---------- 주기 처리 ----------
    def tick(self, now=None):
        """긴급 알림이 확인되지 않으면 escalate_after 초마다 경보 단계를 올린다."""
        now = time.time() if now is None else now
        a = self.active
        if (a is not None and a["state"] == "active" and a["level_no"] == EMERGENCY
                and a["stage"] < MAX_STAGE and now - a["_since"] >= self.escalate_after):
            a["stage"] += 1
            a["_since"] = now
            self._emit_alert()
            return True
        return False

    # ---------- 내보내기 ----------
    def _emit_alert(self):
        self.emit("alert", {k: v for k, v in self.active.items() if not k.startswith("_")})

    def _emit_stats(self, now):
        pending = self.unacked + (1 if self.active and self.active["state"] == "active" else 0)
        self.emit("stats", {"counts": dict(self.counts), "unacked": pending,
                            "time": now_str(now)})
