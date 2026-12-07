"""보고서 그림: 디지털 트윈 하우스를 비스듬히 내려다본 모습 (초인종 / 화재경보 2단계).

표시등이 보이도록 유리(지붕, 창문)와 표지판은 그리지 않는다.

맵 배치(map_scene.py, 맵 파일과 같음을 tests/test_map.py 로 확인)에 house.py 의 표시 함수를 그대로 적용해
블록을 등각 투영으로 그린다. 게임 화면을 캡처한 것이 아니라 블록 자료를 그린 그림이다.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "minecraft"))
from house import MAP_ORIGIN, House  # noqa: E402
from map_scene import BlockRecorder, build_scene  # noqa: E402

WOOL = {0: (236, 236, 236), 4: (245, 200, 40), 5: (110, 190, 50), 7: (75, 75, 75), 8: (150, 150, 150), 14: (200, 45, 45)}
COLOR = {2: (100, 160, 70), 5: (180, 142, 92), 20: (200, 230, 245), 41: (247, 212, 60), 63: (150, 110, 60),
         89: (238, 230, 200), 98: (128, 128, 128), 133: (60, 200, 110), 152: (175, 25, 25)}
A = 12  # 블록 반 폭(픽셀)


def color(b, d):
    return WOOL.get(d, (230, 230, 230)) if b == 35 else COLOR.get(b, (255, 0, 255))


def shade(c, k):
    return tuple(int(v * k) for v in c)


def render(blocks, title, font):
    ox, oy, oz = MAP_ORIGIN
    vis = {p: v for p, v in blocks.items() if v[0] not in (0, 20, 63) and ox - 2 <= p[0] <= ox + 21
           and oz - 1 <= p[2] <= oz + 22}
    for x in range(ox - 2, ox + 22):          # 땅
        for z in range(oz - 1, oz + 23):
            vis.setdefault((x, oy - 1, z), (2, 0))
    W, H = 610, 418
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img, "RGBA")
    cx0, cy0 = W // 2 + 14, 212

    def scr(x, y, z):
        u, v, w = x - ox - 10, y - oy, z - oz - 11
        return cx0 + (u - w) * A, cy0 + (u + w) * A / 2 - v * A * 1.15

    def solid(p):
        b = vis.get(p)
        return b is not None and b[0] not in (20, 63)

    for (x, y, z), (b, dd) in sorted(vis.items(), key=lambda t: (t[0][0] + t[0][2], t[0][1])):
        c = color(b, dd)
        alpha = 70 if b == 20 else 255
        if b == 63:      # 표지판: 작은 판
            px, py = scr(x + 0.5, y, z + 0.5)
            d.rectangle([px - 4, py - 9, px + 4, py - 2], fill=c + (255,))
            continue
        t0, t1, t2, t3 = scr(x, y + 1, z), scr(x + 1, y + 1, z), scr(x + 1, y + 1, z + 1), scr(x, y + 1, z + 1)
        b1, b2, b3 = scr(x + 1, y, z), scr(x + 1, y, z + 1), scr(x, y, z + 1)
        if not solid((x, y + 1, z)):
            d.polygon([t0, t1, t2, t3], fill=c + (alpha,))
        if not solid((x + 1, y, z)):
            d.polygon([t1, t2, b2, b1], fill=shade(c, 0.78) + (alpha,))
        if not solid((x, y, z + 1)):
            d.polygon([t3, t2, b2, b3], fill=shade(c, 0.62) + (alpha,))
    d.text((W // 2, H - 18), title, font=font, fill=(0, 0, 0), anchor="mm")
    return img


def main():
    font = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 22)
    states = []
    for title, apply in [
        ("(a) 초인종: 현관 노랑", lambda h: (h.set_lamp("entrance", "important"),
                                         h.set_pillar(2, "doorbell", "important", 3))),
        ("(b) 화재경보 2단계: 모든 방 빨강", lambda h: (h.set_all_lamps("emergency"), h.set_roof_alarm(True), h.set_stage(2),
                                     h.set_pillar(0, "fire_alarm", "emergency", 1),
                                     h.set_pillar(2, "doorbell", "important", 3))),
    ]:
        rec = BlockRecorder()
        build_scene(rec)
        apply(House(rec, MAP_ORIGIN))
        states.append(render(rec.blocks, title, font))
    W = sum(i.width for i in states)
    out = Image.new("RGB", (W, states[0].height), "white")
    x = 0
    for im in states:
        out.paste(im, (x, 0))
        x += im.width
    path = os.path.join(ROOT, "report", "figures", "fig_minecraft.png")
    out.save(path)
    print(path, out.size)


if __name__ == "__main__":
    main()
