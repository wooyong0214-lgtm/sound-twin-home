"""시험용 미디어를 tests/media/ 에 만든다 (저장소에는 올리지 않는다).

- gesture_ack.avi : MediaPipe 예제 손 사진으로 만든 영상. 앞 3초 Victory, 뒤 3초 Thumb_Up.
- knock.wav, glass.wav : ESC-50 데이터셋의 실제 녹음 (CC BY-NC 3.0, 시험 용도로만 사용)

  python3 tests/make_test_media.py      (opencv, numpy 가 있는 파이썬으로 실행)
"""

import os
import urllib.request

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MEDIA = os.path.join(HERE, "media")
IMG_BASE = "https://storage.googleapis.com/mediapipe-tasks/gesture_recognizer/"
ESC50 = "https://raw.githubusercontent.com/karolpiczak/ESC-50/master/audio/"
SOUNDS = {"knock.wav": "1-101336-A-30.wav", "glass.wav": "1-84536-A-39.wav"}


def fetch(url, path):
    if not os.path.exists(path):
        print("download", url)
        urllib.request.urlretrieve(url, path)
    return path


def letterbox(img, w=640, h=480):
    canvas = np.full((h, w, 3), 90, np.uint8)
    s = min(w / img.shape[1], h / img.shape[0]) * 0.9
    r = cv2.resize(img, (int(img.shape[1] * s), int(img.shape[0] * s)))
    y, x = (h - r.shape[0]) // 2, (w - r.shape[1]) // 2
    canvas[y:y + r.shape[0], x:x + r.shape[1]] = r
    return canvas


def main():
    os.makedirs(MEDIA, exist_ok=True)
    frames = {}
    for name in ("victory", "thumbs_up"):
        p = fetch(IMG_BASE + name + ".jpg", os.path.join(MEDIA, name + ".jpg"))
        frames[name] = letterbox(cv2.imread(p))
    out = os.path.join(MEDIA, "gesture_ack.avi")
    vw = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"MJPG"), 30, (640, 480))
    for name, sec in (("victory", 3), ("thumbs_up", 3)):
        for _ in range(30 * sec):
            vw.write(frames[name])
    vw.release()
    print("made", out)
    for local, remote in SOUNDS.items():
        fetch(ESC50 + remote, os.path.join(MEDIA, local))
    print("media ready:", sorted(os.listdir(MEDIA)))


if __name__ == "__main__":
    main()
