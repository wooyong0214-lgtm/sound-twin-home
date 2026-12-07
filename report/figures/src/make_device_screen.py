"""보고서 그림: AIoT 디바이스 화면 (sound_alert.py 의 draw_overlay 를 그대로 사용)"""
import os
import sys

import cv2

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "raspberrypi", "device"))
from alert_logic import AlertLogic  # noqa: E402
from sound_alert import draw_overlay  # noqa: E402

frame = cv2.imread(os.path.join(ROOT, "tests", "media", "thumbs_up.jpg"))
canvas = cv2.copyMakeBorder(frame, 110, 10, 110, 110, cv2.BORDER_CONSTANT, value=(90, 90, 90))
logic = AlertLogic(emit=lambda c, v: None)
logic.update_sound([("Doorbell", 0.82)], now=100.0)
logic.update_sound([("Ding-dong", 0.64)], now=101.0)
logic.update_gesture("Thumb_Up", now=101.2)
draw_overlay(cv2, canvas, logic, {"top": [("Doorbell", 0.82), ("Ding-dong", 0.64), ("Music", 0.12)], "rms": 0.083})
out = os.path.join(ROOT, "report", "figures", "fig_device.png")
cv2.imwrite(out, canvas)
print(out, canvas.shape)
