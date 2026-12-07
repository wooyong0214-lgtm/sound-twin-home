"""Minecraft 1.18 이후(1.21.8 포함) 월드 파일을 읽는 작은 도구. 맵 검증과 안내도(map_guide.py)에 쓴다.

  w = World("world_soundhome")
  w.block(36, -60, 36)        -> ("minecraft:white_wool", {})
  w.block_entity(36, -50, 34) -> 표지판 NBT

필요한 패키지: nbtlib
"""

import io
import math
import os
import struct
import zlib
import gzip

import nbtlib


def _decompress(kind, data):
    if kind == 1:
        return gzip.decompress(data)
    if kind == 2:
        return zlib.decompress(data)
    if kind == 3:
        return data
    raise ValueError(f"지원하지 않는 청크 압축 방식 {kind} (server.properties 의 region-file-compression=deflate 로 저장할 것)")


class World:
    def __init__(self, path):
        self.path = path
        self._regions = {}
        self._chunks = {}

    def level(self):
        return nbtlib.load(os.path.join(self.path, "level.dat"))["Data"]

    def _region(self, rx, rz):
        if (rx, rz) not in self._regions:
            p = os.path.join(self.path, "region", f"r.{rx}.{rz}.mca")
            self._regions[(rx, rz)] = open(p, "rb").read() if os.path.exists(p) else None
        return self._regions[(rx, rz)]

    def chunk(self, cx, cz):
        """청크 NBT. 파일에 없으면 None."""
        if (cx, cz) in self._chunks:
            return self._chunks[(cx, cz)]
        data, ch = self._region(cx >> 5, cz >> 5), None
        if data:
            i = 4 * ((cx & 31) + (cz & 31) * 32)
            loc = struct.unpack(">I", data[i:i + 4])[0]
            off, cnt = loc >> 8, loc & 0xFF
            if off and cnt:
                length, kind = struct.unpack(">IB", data[off * 4096:off * 4096 + 5])
                raw = _decompress(kind, data[off * 4096 + 5:off * 4096 + 4 + length])
                ch = nbtlib.File.parse(io.BytesIO(raw))
        self._chunks[(cx, cz)] = ch
        return ch

    def chunk_coords(self):
        out = []
        reg_dir = os.path.join(self.path, "region")
        for name in os.listdir(reg_dir):
            if not name.endswith(".mca"):
                continue
            _, rx, rz, _ = name.split(".")
            data = self._region(int(rx), int(rz))
            for lx in range(32):
                for lz in range(32):
                    i = 4 * (lx + lz * 32)
                    if struct.unpack(">I", data[i:i + 4])[0]:
                        out.append((int(rx) * 32 + lx, int(rz) * 32 + lz))
        return sorted(out)

    def block(self, x, y, z):
        """(블록 이름, 속성 dict). 청크나 구역이 없으면 ("minecraft:air", {})."""
        ch = self.chunk(x >> 4, z >> 4)
        if ch is None:
            return ("minecraft:air", {})
        for sec in ch["sections"]:
            if int(sec["Y"]) != y >> 4:
                continue
            states = sec.get("block_states")
            if states is None:
                return ("minecraft:air", {})
            palette = states["palette"]
            if "data" not in states:
                idx = 0
            else:
                bits = max(4, math.ceil(math.log2(len(palette))))
                per_long = 64 // bits
                n = ((y & 15) * 16 + (z & 15)) * 16 + (x & 15)
                word = int(states["data"][n // per_long]) & 0xFFFFFFFFFFFFFFFF
                idx = (word >> ((n % per_long) * bits)) & ((1 << bits) - 1)
            entry = palette[idx]
            props = {k: str(v) for k, v in entry.get("Properties", {}).items()}
            return (str(entry["Name"]), props)
        return ("minecraft:air", {})

    def block_entity(self, x, y, z):
        ch = self.chunk(x >> 4, z >> 4)
        if ch is None:
            return None
        for be in ch.get("block_entities", []):
            if (int(be["x"]), int(be["y"]), int(be["z"])) == (x, y, z):
                return be
        return None
