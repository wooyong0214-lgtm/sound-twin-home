"""리허설 촬영본(휴대폰) 네 개로 데모 영상 완성본을 만든다.

python make_demo.py <촬영본 폴더>  ->  SoundHome_demo.mp4
ffmpeg 은 imageio-ffmpeg 패키지에 들어 있는 것을 쓴다 (pip install imageio-ffmpeg).
촬영본(mp4 네 개)과 완성본은 용량이 커서 저장소에 넣지 않았다. 완성본은 유튜브에 있다.
"""
import os
import shutil
import subprocess
import sys

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "raw")
CLIP = {
    "tour": os.path.join(SRC, "4ece1d2c-20261214_003037.mp4"),
    "doorbell": os.path.join(SRC, "ef92df11-20261214_003323.mp4"),
    "fire": os.path.join(SRC, "a774f345-20261214_003432.mp4"),
    "pillars": os.path.join(SRC, "7e47af3c-20261214_003536.mp4"),
}
WORK = os.path.join(HERE, "work")
OUT = os.path.join(HERE, "SoundHome_demo.mp4")
W, H, FPS = 1920, 1080, 30
FADE = 0.3

BLUE = "0x1F6FB2@0.88"
RED = "0xC0392B@0.92"

# 영상 조각: (원본, 시작 초, 끝 초, 배속, 왼쪽 위 표시, 표시 색, [(출력 기준 시작, 끝, 자막)])
# 카드: ("card", 길이, [(글자, 크기, y 위치)])
PLAN = [
    ("card", 6, [
        ("Sound Home", 110, 330),
        ("청각장애인을 위한 소리 알림 디지털 트윈", 56, 500),
        ("라즈베리파이 5 · YAMNet · MediaPipe 제스처 · nCube-Thyme · Mobius · Minecraft", 34, 640),
    ]),
    ("tour", 0.0, 3.0, 0.6, "시연 환경", BLUE, [
        (0, 5, "왼쪽 노트북: Mobius 서버와 Minecraft 디지털 트윈\n오른쪽 모니터: 라즈베리파이 5 (마이크, 카메라, 알림 화면)"),
    ]),
    ("tour", 21.0, 42.0, 1.5, "디지털 트윈 둘러보기", BLUE, [
        (0, 14, "마당 기둥: 소리 종류별로 오늘 알림이 온 횟수만큼 기둥이 높아짐\n빨강은 긴급, 노랑은 중요, 초록은 생활 소리"),
    ]),
    ("tour", 42.0, 84.0, 2.0, "디지털 트윈 둘러보기", BLUE, [
        (0, 21, "집 모형: 유리 지붕 아래 현관, 거실, 주방, 침실\n방마다 바닥과 천장에 알림 표시등"),
    ]),
    ("tour", 87.0, 105.0, 1.5, "디지털 트윈 둘러보기", BLUE, [
        (0, 12, "위에서 본 집. 알림이 오면 그 방의 표시등이 켜짐\n(노란 칸은 거실에 전화벨 알림이 켜진 상태)"),
    ]),
    ("card", 4, [
        ("1. 초인종", 90, 400),
        ("실제 마이크로 인식하고 엄지 척으로 확인", 50, 560),
    ]),
    ("doorbell", 0.0, 33.0, 1.0, "초인종 · 실제 마이크 인식", BLUE, [
        (0, 7.5, "휴대폰으로 초인종 소리를 골라 파이 마이크 앞에서 재생"),
        (7.5, 21, "YAMNet이 Doorbell로 분류 → Mobius에 alert 저장\n→ Minecraft 현관 표시등이 노랗게 켜짐"),
        (21, 33, "카메라에 엄지 척을 1초 유지 → 알림 확인 처리, 표시등 꺼짐"),
    ]),
    ("card", 6, [
        ("2. 화재경보", 90, 360),
        ("시뮬레이션 입력", 60, 500),
        ("헤드셋 마이크로는 화재경보 소리가 인식되지 않아\n같은 프로그램에 콘솔 입력으로 화재경보를 넣음", 40, 640),
    ]),
    ("fire", 3.0, 40.0, 1.0, "화재경보 · 시뮬레이션 입력", RED, [
        (0, 11, "노트북에서 파이 디바이스로 fire_alarm 입력 전송"),
        (11, 30, "긴급 알림: 집 전체 표시등이 빨갛게 깜빡이고 지붕 테두리가 빨강"),
        (30, 37, "파이 화면: ALERT: FIRE ALARM @ all (stage 1)"),
    ]),
    ("card", 6, [
        ("확인하지 않으면 경보 단계가 오름", 64, 380),
        ("30초마다 한 단계씩, 최대 3단계", 46, 520),
        ("서버 기록  00:35:24 2단계 경보  ·  00:35:54 3단계 경보", 38, 640),
    ]),
    ("pillars", 0.0, 8.7, 1.0, "마당 기둥", BLUE, [
        (0, 8.7, "알림이 쌓인 마당 기둥: 빨강 화재경보, 노랑 초인종"),
    ]),
    ("card", 6, [
        ("Sound Home", 100, 360),
        ("소리 인식 → oneM2M Mobius → Minecraft 디지털 트윈", 46, 530),
        ("화재경보처럼 놓치면 위험한 소리를 잡으려면 사방의 소리를 고르게 받는 USB 마이크가 필요함 (시험에서 확인)", 32, 650),
    ]),
]


def write_text(name, text):
    path = os.path.join(WORK, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return name


def run(args):
    r = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y"] + args, cwd=WORK)
    if r.returncode:
        sys.exit(f"ffmpeg 실패: {args}")


def fades(dur):
    v = f"fade=t=in:st=0:d={FADE},fade=t=out:st={dur - FADE:.3f}:d={FADE}"
    a = f"afade=t=in:st=0:d={FADE},afade=t=out:st={dur - FADE:.3f}:d={FADE}"
    return v, a


ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
       "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", "-video_track_timescale", "30000"]


def make_card(i, dur, lines):
    draws = []
    for j, (text, size, y) in enumerate(lines):
        tf = write_text(f"c{i}_{j}.txt", text)
        draws.append(f"drawtext=fontfile=font_b.ttf:textfile={tf}:fontsize={size}:fontcolor=white"
                     f":line_spacing=14:text_align=center:x=(w-text_w)/2:y={y}")
    v, a = fades(dur)
    vf = ",".join(draws + [v])
    out = f"seg{i:02d}.mp4"
    run(["-f", "lavfi", "-i", f"color=c=0x14202e:s={W}x{H}:r={FPS}:d={dur}",
         "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", str(dur),
         "-vf", vf, "-af", a] + ENC + [out])
    return out


def make_clip(i, key, start, end, speed, tag, tag_color, caps):
    dur = (end - start) / speed
    draws = []
    tf = write_text(f"t{i}.txt", tag)
    draws.append(f"drawtext=fontfile=font_b.ttf:textfile={tf}:fontsize=38:fontcolor=white"
                 f":box=1:boxcolor={tag_color}:boxborderw=16:x=40:y=40")
    for j, (a, b, text) in enumerate(caps):
        cf = write_text(f"s{i}_{j}.txt", text)
        draws.append(f"drawtext=fontfile=font_b.ttf:textfile={cf}:fontsize=46:fontcolor=white"
                     f":line_spacing=2:text_align=center:box=1:boxcolor=black@0.65:boxborderw=22"
                     f":x=(w-text_w)/2:y=h-text_h-80:enable='between(t,{a},{b})'")
    v, af = fades(dur)
    vchain = (f"[0:v]setpts=(PTS-STARTPTS)/{speed},scale={W}:{H}:force_original_aspect_ratio=decrease,"
              f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,fps={FPS},format=yuv420p," + ",".join(draws) + f",{v}[v]")
    achain = f"[0:a]asetpts=PTS-STARTPTS,atempo={speed},aresample=48000,{af}[a]"
    out = f"seg{i:02d}.mp4"
    run(["-ss", str(start), "-t", str(end - start), "-i", CLIP[key],
         "-filter_complex", vchain + ";" + achain, "-map", "[v]", "-map", "[a]",
         "-t", f"{dur:.3f}"] + ENC + [out])
    return out


def main():
    os.makedirs(WORK, exist_ok=True)
    shutil.copy(r"C:\Windows\Fonts\malgunbd.ttf", os.path.join(WORK, "font_b.ttf"))
    segs = []
    for i, item in enumerate(PLAN):
        if item[0] == "card":
            segs.append(make_card(i, item[1], item[2]))
        else:
            segs.append(make_clip(i, *item))
        print("완료", segs[-1])
    with open(os.path.join(WORK, "list.txt"), "w", encoding="utf-8") as f:
        f.writelines(f"file '{s}'\n" for s in segs)
    run(["-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "-movflags", "+faststart", OUT])
    print("완성", OUT)


if __name__ == "__main__":
    main()


