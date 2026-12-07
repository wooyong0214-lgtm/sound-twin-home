"""맵 파일(world_soundhome)을 읽어 위에서 내려다본 좌표 안내도(PNG)를 그린다.

블록은 월드 파일에서 다시 읽어 그리므로, 그림이 곧 맵 파일의 실제 내용이다.

  python3 map_guide.py                      # world_soundhome -> map_guide.png
  python3 map_guide.py --world 다른월드 --out 다른그림.png

필요한 패키지: anvil-parser, pillow
"""

import argparse
import json
import os

import anvil
from PIL import Image, ImageDraw, ImageFont

from sound_map import LEVEL_KO, ROOMS, SOUNDS

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_CANDIDATES = [
    "C:/Windows/Fonts/malgun.ttf", "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
]
WOOL = {0: (235, 235, 235), 4: (240, 200, 40), 5: (110, 190, 50), 14: (190, 45, 45), 7: (70, 70, 70), 8: (150, 150, 150)}
COLOR = {2: (96, 150, 70), 3: (130, 95, 60), 5: (176, 140, 90), 7: (60, 60, 60), 20: (190, 225, 240),
         41: (245, 210, 60), 63: (150, 110, 60), 89: (250, 225, 130), 98: (125, 125, 125),
         133: (60, 200, 110), 152: (170, 20, 20)}
SCALE = 24


def font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


class WorldReader:
    def __init__(self, world):
        self.world = world
        self.regions, self.chunks = {}, {}

    def block(self, x, y, z):
        cx, cz = x >> 4, z >> 4
        if (cx, cz) not in self.chunks:
            rk = (cx >> 5, cz >> 5)
            if rk not in self.regions:
                path = os.path.join(self.world, "region", f"r.{rk[0]}.{rk[1]}.mca")
                self.regions[rk] = anvil.Region.from_file(path) if os.path.exists(path) else None
            try:
                self.chunks[(cx, cz)] = anvil.Chunk.from_region(self.regions[rk], cx, cz) if self.regions[rk] else None
            except Exception:
                self.chunks[(cx, cz)] = None
        c = self.chunks[(cx, cz)]
        if c is None:
            return (0, 0)
        b = c.get_block(x & 15, y, z & 15)
        return (b.id, b.data)


def top_color(r, x, z, ymax):
    """위에서 본 색: 유리는 아래 블록에 하늘색을 섞어 지붕 아래 표시등이 보이게 한다."""
    glass = False
    for y in range(ymax, -1, -1):
        b, d = r.block(x, y, z)
        if b == 0:
            continue
        if b == 20:
            glass = True
            continue
        c = WOOL.get(d, (200, 200, 200)) if b == 35 else COLOR.get(b, (200, 0, 200))
        if glass:
            c = tuple(int(v * 0.75 + w * 0.25) for v, w in zip(c, (170, 215, 240)))
        return c, b
    return (255, 255, 255), 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", default=os.path.join(HERE, "world_soundhome"))
    ap.add_argument("--out", default=os.path.join(HERE, "map_guide.png"))
    a = ap.parse_args()
    meta = json.load(open(os.path.join(a.world, "soundhome_map.json"), encoding="utf-8"))
    ox, oy, oz = meta["origin"]
    sx, sy, sz = meta["spawn"]
    r = WorldReader(a.world)

    x0, x1 = ox - 6, ox + 24
    z0, z1 = sz - 5, oz + 24
    ml, mt, legend_w = 70, 70, 520
    W, H = ml + (x1 - x0 + 1) * SCALE + legend_w, mt + (z1 - z0 + 1) * SCALE + 40
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    f_s, f_m, f_l = font(14), font(18), font(24)

    def px(x, z):
        return ml + (x - x0) * SCALE, mt + (z - z0) * SCALE

    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            c, b = top_color(r, x, z, oy + 20)
            X, Z = px(x, z)
            d.rectangle([X, Z, X + SCALE - 1, Z + SCALE - 1], fill=c)
            if b == 63:
                d.rectangle([X + 7, Z + 7, X + SCALE - 8, Z + SCALE - 8], fill=(90, 60, 30))

    # 눈금 (4칸마다)
    for x in range(x0, x1 + 1):
        if x % 4 == 0:
            X, _ = px(x, z0)
            d.line([X, mt, X, mt + (z1 - z0 + 1) * SCALE], fill=(0, 0, 0, 60), width=1)
            d.text((X, mt - 22), str(x), font=f_s, fill="black", anchor="mm")
    for z in range(z0, z1 + 1):
        if z % 4 == 0:
            _, Z = px(x0, z)
            d.line([ml, Z, ml + (x1 - x0 + 1) * SCALE, Z], fill=(0, 0, 0), width=1)
            d.text((ml - 10, Z), str(z), font=f_s, fill="black", anchor="rm")
    d.text((ml + (x1 - x0 + 1) * SCALE // 2, 18), "X →  (동쪽)", font=f_m, fill="black", anchor="mm")
    d.text((14, mt + 10), "Z", font=f_m, fill="black")
    d.text((14, mt + 32), "↓", font=f_m, fill="black")
    d.text((14, mt + 54), "남", font=f_s, fill="black")

    # 방 이름, 기둥 번호, 기준점, 스폰
    for room, (rx, _, rz) in meta["rooms"].items():
        X, Z = px(rx, rz - 2)
        d.text((X + SCALE // 2, Z + SCALE // 2), ROOMS[room], font=f_m, fill="black", anchor="mm",
               stroke_width=3, stroke_fill="white")
    for i, (key, (bx, _, bz)) in enumerate(meta["pillars"].items(), 1):
        X, Z = px(bx, bz + 2)
        d.text((X + SCALE // 2, Z + SCALE // 2), str(i), font=f_m, fill="black", anchor="mm")
    X, Z = px(ox, oz)
    d.ellipse([X - 7, Z - 7, X + 7, Z + 7], outline=(220, 0, 0), width=3)
    d.text((X - 10, Z - 12), f"기준점 ({ox},{oy},{oz})", font=f_s, fill=(200, 0, 0), anchor="rb",
           stroke_width=2, stroke_fill="white")
    X, Z = px(sx, sz)
    d.regular_polygon((X + SCALE // 2, Z + SCALE // 2, 10), 5, fill=(220, 0, 0))
    d.text((X + SCALE + 6, Z + SCALE // 2), f"스폰·전망대 ({sx},{sy},{sz})", font=f_s, fill=(200, 0, 0),
           anchor="lm", stroke_width=2, stroke_fill="white")

    # 범례
    L = ml + (x1 - x0 + 1) * SCALE + 30
    y = mt
    lines = [("Sound Home 맵 좌표 안내", f_l), (f"Minecraft {meta['minecraft']} 평지 월드, 위에서 본 모습", f_s),
             ("", f_s), (f"집 기준점 ({ox}, {oy}, {oz})  바닥 Y={oy}", f_m),
             (f"집 크기 X {ox}~{ox + 16}, Z {oz}~{oz + 16}, 유리 지붕 Y={oy + 5}", f_s),
             (f"스폰(전망대) ({sx}, {sy}, {sz})  남쪽을 보면 집", f_s), ("", f_s),
             ("방 표시등 (바닥 3x3 가운데, 천장 Y=%d)" % (oy + 4), f_m)]
    lines += [(f"  {ROOMS[k]:<4} ({x}, {yy}, {z})", f_s) for k, (x, yy, z) in meta["rooms"].items()]
    lines += [(f"경보 단계 블록 ({ox + 8}, {oy + 6}~{oy + 8}, {oz + 8})", f_s), ("", f_s),
              (f"마당 기둥 (Z={oz + 19}, 높이 Y={oy}~{oy + meta['pillar_max'] - 1})", f_m)]
    for i, (key, (bx, _, _)) in enumerate(meta["pillars"].items(), 1):
        lines.append((f"  {i:>2}. {SOUNDS[key]['ko']} ({LEVEL_KO[SOUNDS[key]['level']]})  x={bx}", f_s))
    lines += [("", f_s), ("색: 노랑 중요 · 초록 생활 · 빨강 긴급 · 흰색 꺼짐", f_s),
              ("갈색 작은 네모: 이름 표지판", f_s)]
    for text, fnt in lines:
        d.text((L, y), text, font=fnt, fill="black")
        y += fnt.size + 8
    img.save(a.out)
    print("[GUIDE]", a.out, img.size)


if __name__ == "__main__":
    main()
