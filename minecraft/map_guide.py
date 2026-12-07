"""맵 파일(world_soundhome, Minecraft 1.21.8)을 읽어 위에서 내려다본 좌표 안내도(PNG)를 그린다.

블록은 월드 파일에서 다시 읽어 그리므로, 그림이 곧 맵 파일의 실제 내용이다.

  python3 map_guide.py                      # world_soundhome -> map_guide.png
  python3 map_guide.py --world 다른월드 --out 다른그림.png

필요한 패키지: nbtlib, pillow
"""

import argparse
import os

from PIL import Image, ImageDraw, ImageFont

from house import MAP_ORIGIN, PILLAR_MAX, ROOM_CENTER, YARD_Z
from mcworld import World
from sound_map import LEVEL_KO, ROOMS, SOUNDS

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_CANDIDATES = [
    "C:/Windows/Fonts/malgun.ttf", "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
]
COLOR = {"white_wool": (235, 235, 235), "yellow_wool": (240, 200, 40), "lime_wool": (110, 190, 50),
         "red_wool": (190, 45, 45), "gray_wool": (70, 70, 70), "light_gray_wool": (150, 150, 150),
         "grass_block": (96, 150, 70), "dirt": (130, 95, 60), "oak_planks": (176, 140, 90), "bedrock": (60, 60, 60),
         "glass": (190, 225, 240), "gold_block": (245, 210, 60), "oak_sign": (150, 110, 60),
         "glowstone": (250, 225, 130), "stone_bricks": (125, 125, 125), "emerald_block": (60, 200, 110),
         "redstone_block": (170, 20, 20)}
SCALE = 24


def font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def top_color(w, x, z, ytop, ybottom):
    """위에서 본 색: 유리는 아래 블록에 하늘색을 섞어 지붕 아래 표시등이 보이게 한다."""
    glass = False
    for y in range(ytop, ybottom - 1, -1):
        name = w.block(x, y, z)[0].replace("minecraft:", "")
        if name == "air":
            continue
        if name == "glass":
            glass = True
            continue
        c = COLOR.get(name, (200, 0, 200))
        if glass:
            c = tuple(int(v * 0.75 + u * 0.25) for v, u in zip(c, (170, 215, 240)))
        return c, name
    return (255, 255, 255), "air"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", default=os.path.join(HERE, "world_soundhome"))
    ap.add_argument("--out", default=os.path.join(HERE, "map_guide.png"))
    ap.add_argument("--origin", type=int, nargs=3, default=list(MAP_ORIGIN), help="맵을 만들 때 쓴 집 기준점")
    a = ap.parse_args()
    ox, oy, oz = a.origin
    w = World(a.world)
    lv = w.level()
    sx, sy, sz = int(lv["SpawnX"]), int(lv["SpawnY"]), int(lv["SpawnZ"])
    version = str(lv["Version"]["Name"])
    rooms = {r: (ox + cx, oy, oz + cz) for r, (cx, cz) in ROOM_CENTER.items()}
    pillars = {k: (ox + i * 2, oy, oz + YARD_Z) for i, k in enumerate(SOUNDS)}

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
            c, b = top_color(w, x, z, oy + 20, oy - 4)
            X, Z = px(x, z)
            d.rectangle([X, Z, X + SCALE - 1, Z + SCALE - 1], fill=c)
            if b == "oak_sign":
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
    for room, (rx, _, rz) in rooms.items():
        X, Z = px(rx, rz - 2)
        d.text((X + SCALE // 2, Z + SCALE // 2), ROOMS[room], font=f_m, fill="black", anchor="mm",
               stroke_width=3, stroke_fill="white")
    for i, (key, (bx, _, bz)) in enumerate(pillars.items(), 1):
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
    lines = [("Sound Home 맵 좌표 안내", f_l), (f"Minecraft {version} 평지 월드, 위에서 본 모습", f_s),
             ("", f_s), (f"집 기준점 ({ox}, {oy}, {oz})  바닥 Y={oy}", f_m),
             (f"집 크기 X {ox} ~ {ox + 16}, Z {oz} ~ {oz + 16}, 유리 지붕 Y={oy + 5}", f_s),
             (f"스폰(전망대) ({sx}, {sy}, {sz})  남쪽을 보면 집", f_s), ("", f_s),
             ("방 표시등 (바닥 3x3 가운데, 천장 Y=%d)" % (oy + 4), f_m)]
    lines += [(f"  {ROOMS[k]:<4} ({x}, {yy}, {z})", f_s) for k, (x, yy, z) in rooms.items()]
    lines += [(f"경보 단계 블록 ({ox + 8}, {oy + 6} ~ {oy + 8}, {oz + 8})", f_s), ("", f_s),
              (f"마당 기둥 (Z={oz + 19}, 높이 Y={oy} ~ {oy + PILLAR_MAX - 1})", f_m)]
    for i, (key, (bx, _, _)) in enumerate(pillars.items(), 1):
        lines.append((f"  {i:>2}. {SOUNDS[key]['ko']} ({LEVEL_KO[SOUNDS[key]['level']]})  x={bx}", f_s))
    lines += [("", f_s), ("색: 노랑 중요 · 초록 생활 · 빨강 긴급 · 흰색 꺼짐", f_s),
              ("갈색 작은 네모: 이름 표지판", f_s), ("", f_s),
              ("좌표는 게임 화면(F3) 좌표다. RaspberryJuice 가 RELATIVE", f_s),
              (f"방식이면 파이썬 좌표 = 화면 좌표 - 스폰({sx}, {sy}, {sz})", f_s)]
    for text, fnt in lines:
        d.text((L, y), text, font=fnt, fill="black")
        y += fnt.size + 8
    img.save(a.out)
    print("[GUIDE]", a.out, img.size)


if __name__ == "__main__":
    main()
