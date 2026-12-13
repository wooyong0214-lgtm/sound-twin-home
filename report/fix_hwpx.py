"""build_report.js 가 만든 HWPX 의 그림 정보를 바로잡는다.

rhwp 는 양식의 그림 자리에 새 그림을 넣을 때 원래 그림의 원본 크기(orgSz, imgRect, imgDim)를
그대로 남겨 두어, 한글에서 열면 그림이 틀 안에서 작게 그려진다. 새 그림의 픽셀 크기로 이 값들을
다시 쓰고, 확대 비율(scaMatrix)을 틀 크기(curSz)에 맞춘다.

    python fix_hwpx.py build/report.hwpx "표 5."

뒤에 문단의 첫 글자를 주면 그 문단 앞에서 단을 나눈다 (표 제목만 앞 단 끝에 남는 경우).
"""
import re
import struct
import sys
import zipfile

PX = 75  # 1px = 75 HWPUNIT (96dpi)


def png_size(data):
    return struct.unpack(">II", data[16:24])


def fix_pic(pic, sizes):
    ref = re.search(r'binaryItemIDRef="(\w+)"', pic).group(1)
    if ref not in sizes:
        return pic, False
    clip = re.search(r'<hp:imgClip left="0" right="(\d+)" top="0" bottom="(\d+)"/>', pic)
    dim = re.search(r'<hp:imgDim dimwidth="(\d+)" dimheight="(\d+)"/>', pic)
    if not clip or not dim or clip.groups() == dim.groups():
        return pic, False
    w, h = (v * PX for v in sizes[ref])
    cw, ch = map(int, re.search(r'<hp:curSz width="(\d+)" height="(\d+)"/>', pic).groups())
    pic = re.sub(r'<hp:orgSz width="\d+" height="\d+"/>', f'<hp:orgSz width="{w}" height="{h}"/>', pic)
    pic = re.sub(r'<hp:imgDim dimwidth="\d+" dimheight="\d+"/>', f'<hp:imgDim dimwidth="{w}" dimheight="{h}"/>', pic)
    pic = re.sub(r'<hp:imgClip left="0" right="\d+" top="0" bottom="\d+"/>',
                 f'<hp:imgClip left="0" right="{w}" top="0" bottom="{h}"/>', pic)
    pic = re.sub(r'<hp:imgRect>.*?</hp:imgRect>',
                 f'<hp:imgRect><hc:pt0 x="0" y="0"/><hc:pt1 x="{w}" y="0"/><hc:pt2 x="{w}" y="{h}"/>'
                 f'<hc:pt3 x="0" y="{h}"/></hp:imgRect>', pic, flags=re.S)
    pic = re.sub(r'<hc:transMatrix [^>]*/>', '<hc:transMatrix e1="1" e2="0" e3="0" e4="0" e5="1" e6="0"/>', pic)
    pic = re.sub(r'<hc:scaMatrix [^>]*/>',
                 f'<hc:scaMatrix e1="{cw / w:.7f}" e2="0" e3="0" e4="0" e5="{ch / h:.7f}" e6="0"/>', pic)
    pic = re.sub(r'<hp:rotationInfo angle="0" centerX="\d+" centerY="\d+"',
                 f'<hp:rotationInfo angle="0" centerX="{cw // 2}" centerY="{ch // 2}"', pic)
    return pic, True


def column_break(text, prefix):
    """글자가 prefix 로 시작하는 문단 앞에서 단을 나눈다 (표 제목과 표가 다른 단으로 갈라질 때)."""
    for m in re.finditer(r'<hp:p id="\d+"[^>]*>', text):
        start = m.end()
        body = re.sub(r"<[^>]+>", "", text[start:text.find("</hp:p>", start)])
        if body.startswith(prefix):
            tag = re.sub(r'columnBreak="\d"', 'columnBreak="1"', m.group(0))
            return text[:m.start()] + tag + text[m.end():], True
    return text, False


def para_text(text, start):
    return re.sub(r"<[^>]+>", "", text[start:text.find("</hp:p>", start)])


def keep_captions(section, header):
    """표 제목 문단(한글, 영문)과 그림의 한글 제목 문단이 다음 문단과 같은 단에 오도록 '다음 문단과 함께'를 켠다.

    rhwp 의 applyParaFormat(keepWithNext) 은 HWPX 로 내보낼 때 빠지므로, 제목 문단이 쓰는 문단 모양을
    복제해 keepWithNext="1" 로 바꾼 새 모양을 가리키게 한다.
    """
    targets = []
    paras = list(re.finditer(r'<hp:p id="\d+"[^>]*>', section))
    for k, m in enumerate(paras):
        text = para_text(section, m.end())
        if re.match(r"(표|Table|그림) \d+\. ", text):
            targets.append(m)
            # 그림 문단도 바로 뒤의 한글 제목과 같은 단에 둔다
            if text.startswith("그림") and k and "<hp:pic" in section[paras[k - 1].end():m.start()]:
                targets.append(paras[k - 1])
    targets.sort(key=lambda m: m.start())
    if not targets:
        return section, header, 0
    ids = sorted({re.search(r'paraPrIDRef="(\d+)"', m.group(0)).group(1) for m in targets})
    next_id = max(int(i) for i in re.findall(r'<hh:paraPr id="(\d+)"', header)) + 1
    new_id = {}
    clones = []
    for old in ids:
        src = re.search(rf'<hh:paraPr id="{old}".*?</hh:paraPr>', header, re.S).group(0)
        clone = src.replace(f'<hh:paraPr id="{old}"', f'<hh:paraPr id="{next_id}"', 1)
        clone = re.sub(r'keepWithNext="\d"', 'keepWithNext="1"', clone)
        clones.append(clone)
        new_id[old] = str(next_id)
        next_id += 1
    end = header.index("</hh:paraProperties>")
    header = header[:end] + "".join(clones) + header[end:]
    header = re.sub(r'(<hh:paraProperties itemCnt=")(\d+)"',
                    lambda m: f'{m.group(1)}{int(m.group(2)) + len(clones)}"', header)
    for m in reversed(targets):
        tag = re.sub(r'paraPrIDRef="(\d+)"', lambda k: f'paraPrIDRef="{new_id[k.group(1)]}"', m.group(0))
        section = section[:m.start()] + tag + section[m.end():]
    return section, header, len(targets)


def hyperlinks(section, header):
    """URL 만 있는 문단(논문 끝의 유튜브, 깃허브 링크)을 누르면 열리는 하이퍼링크로 바꾼다.

    한글이 저장하는 HWPX 와 같은 꼴로 fieldBegin(HYPERLINK) ~ fieldEnd 를 두르고,
    글자는 파란색 밑줄 모양(본래 글자 모양을 복제)으로 바꾼다.
    """
    pat = re.compile(r'<hp:run charPrIDRef="(\d+)"><hp:t>(https?://[^<\s]+)</hp:t></hp:run>(?=<hp:linesegarray>)')
    found = list(pat.finditer(section))
    if not found:
        return section, header, 0
    next_id = max(int(i) for i in re.findall(r'<hh:charPr id="(\d+)"', header)) + 1
    blue = {}
    clones = []
    for old in sorted({m.group(1) for m in found}):
        src = re.search(rf'<hh:charPr id="{old}".*?</hh:charPr>', header, re.S).group(0)
        clone = src.replace(f'<hh:charPr id="{old}"', f'<hh:charPr id="{next_id}"', 1)
        clone = re.sub(r'textColor="#[0-9A-Fa-f]{6}"', 'textColor="#0000FF"', clone, count=1)
        clone = re.sub(r'<hh:underline [^>]*/>', '<hh:underline type="BOTTOM" shape="SOLID" color="#0000FF"/>', clone)
        clones.append(clone)
        blue[old] = str(next_id)
        next_id += 1
    end = header.index("</hh:charProperties>")
    header = header[:end] + "".join(clones) + header[end:]
    header = re.sub(r'(<hh:charProperties itemCnt=")(\d+)"',
                    lambda m: f'{m.group(1)}{int(m.group(2)) + len(clones)}"', header)
    for k, m in enumerate(reversed(found)):
        url = m.group(2)
        fid, bid = 1700000000 + k, 600000000 + k
        cmd = url.replace(":", "\\:") + ";1;0;0;"
        run = (f'<hp:run charPrIDRef="{blue[m.group(1)]}"><hp:ctrl>'
               f'<hp:fieldBegin id="{fid}" type="HYPERLINK" name="" editable="0" dirty="1" zorder="-1" fieldid="{bid}">'
               f'<hp:parameters cnt="6" name="">'
               f'<hp:integerParam name="Prop">0</hp:integerParam>'
               f'<hp:stringParam name="Command">{cmd}</hp:stringParam>'
               f'<hp:stringParam name="Path">{url}</hp:stringParam>'
               f'<hp:stringParam name="Category">HWPHYPERLINK_TYPE_URL</hp:stringParam>'
               f'<hp:stringParam name="TargetType">HWPHYPERLINK_TARGET_DOCUMENT_DONTCARE</hp:stringParam>'
               f'<hp:stringParam name="DocOpenType">HWPHYPERLINK_JUMP_NEWTAB</hp:stringParam>'
               f'</hp:parameters></hp:fieldBegin></hp:ctrl>'
               f'<hp:t>{url}</hp:t>'
               f'<hp:ctrl><hp:fieldEnd beginIDRef="{fid}" fieldid="{bid}"/></hp:ctrl></hp:run>')
        section = section[:m.start()] + run + section[m.end():]
    return section, header, len(found)


def main(path, breaks=()):
    with zipfile.ZipFile(path) as z:
        items = [(i, z.read(i.filename)) for i in z.infolist()]
    sizes = {}
    for info, data in items:
        m = re.match(r"BinData/(\w+)\.png$", info.filename)
        if m:
            sizes[m.group(1)] = png_size(data)
    fixed = 0
    # 표 제목 문단의 '다음 문단과 함께' (본문은 section0 하나, 문단 모양은 header)
    names = [i.filename for i, _ in items]
    data_of = dict((i.filename, d) for i, d in items)
    sec, hdr = "Contents/section0.xml", "Contents/header.xml"
    if sec in names and hdr in names:
        s, h, n = keep_captions(data_of[sec].decode("utf-8"), data_of[hdr].decode("utf-8"))
        s, h, nl = hyperlinks(s, h)
        print(f"hyperlinks: {nl}")
        items = [(i, s.encode("utf-8") if i.filename == sec else h.encode("utf-8") if i.filename == hdr else d)
                 for i, d in items]
        print(f"caption keep-with-next: {n}")
    out = []
    for info, data in items:
        if re.match(r"Contents/section\d+\.xml$", info.filename):
            text = data.decode("utf-8")

            def repl(m):
                nonlocal fixed
                pic, changed = fix_pic(m.group(0), sizes)
                fixed += changed
                return pic

            text = re.sub(r"<hp:pic\b.*?</hp:pic>", repl, text, flags=re.S)
            for prefix in breaks:
                text, done = column_break(text, prefix)
                print(f"column break before '{prefix}': {done}")
            data = text.encode("utf-8")
        out.append((info, data))
    with zipfile.ZipFile(path, "w") as z:
        for info, data in out:
            # mimetype 은 압축하지 않고 맨 앞에 둔다 (HWPX/OPC 규칙)
            comp = zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED
            z.writestr(info.filename, data, compress_type=comp)
    print(f"fixed pictures: {fixed}")


if __name__ == "__main__":
    # python fix_hwpx.py build/report.hwpx ["표 5."...]  (뒤의 값은 단을 나눌 문단의 첫 글자)
    main(sys.argv[1], sys.argv[2:])
