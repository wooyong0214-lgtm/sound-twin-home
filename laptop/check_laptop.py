"""노트북(PC) 환경 점검 스크립트: Mobius, SoundHome 리소스, freeboard 대시보드.

  python3 check_laptop.py --mobius http://127.0.0.1:7579

추가 설치 없이 파이썬 표준 라이브러리만 쓴다.
FAIL 이 하나라도 있으면 종료 코드 1 을 돌려준다.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
results = []


def report(status, name, detail=""):
    results.append(status)
    print(f"[{status}] {name}" + (f" - {detail}" if detail else ""))


def check(name, fn, warn_only=False):
    try:
        report("PASS", name, fn() or "")
        return True
    except Exception as e:
        report("WARN" if warn_only else "FAIL", name, f"{type(e).__name__}: {e}")
        return False


def m2m_get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/json", "X-M2M-RI": "check-laptop",
                                               "X-M2M-Origin": "SCheckLaptop"})
    try:
        with urllib.request.urlopen(req, timeout=3) as r:
            return r.status, dict(r.headers), json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mobius", default="http://127.0.0.1:7579")
    ap.add_argument("--cse", default="Mobius")
    ap.add_argument("--ae", default="SoundHome")
    ap.add_argument("--origin", default="http://localhost:8080", help="CORS 점검에 쓸 브라우저 Origin")
    a = ap.parse_args()
    base = a.mobius.rstrip("/")
    ae_url = f"{base}/{a.cse}/{a.ae}"
    print("== 노트북 환경 점검 ==")

    def cse():
        code, _, body = m2m_get(f"{base}/{a.cse}")
        if code != 200:
            raise RuntimeError(f"HTTP {code} (Mobius 가 실행 중인지 확인)")
        return f"CSEBase {body['m2m:cb'].get('rn')} csi={body['m2m:cb'].get('csi')}"

    if not check("Mobius 서버 응답", cse):
        sys.exit(1)

    def ae():
        code, _, body = m2m_get(ae_url)
        if code != 200:
            raise RuntimeError(f"HTTP {code} (라즈베리파이에서 nCube-Thyme 을 실행하면 생성됨)")
        return f"AE {body['m2m:ae'].get('rn')} aei={body['m2m:ae'].get('aei')}"

    if check("AE SoundHome", ae):
        for cnt in ("sound", "alert", "stats"):
            def la(cnt=cnt):
                code, _, _ = m2m_get(f"{ae_url}/{cnt}")
                if code != 200:
                    raise RuntimeError(f"컨테이너 없음 (HTTP {code})")
                code, _, body = m2m_get(f"{ae_url}/{cnt}/la")
                if code == 404:
                    return "컨테이너 있음, 아직 데이터 없음"
                con = body.get("m2m:cin", {}).get("con")
                return "최신값 " + json.dumps(con, ensure_ascii=False)[:90]
            check(f"컨테이너 {cnt}", la)

    def cors():
        req = urllib.request.Request(f"{ae_url}/alert/la", method="OPTIONS", headers={
            "Origin": a.origin, "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "accept,x-m2m-ri,x-m2m-origin"})
        try:
            with urllib.request.urlopen(req, timeout=3) as r:
                h = {k.lower(): v for k, v in r.headers.items()}
                code = r.status
        except urllib.error.HTTPError as e:
            h = {k.lower(): v for k, v in e.headers.items()}
            code = e.code
        allow_o = h.get("access-control-allow-origin", "")
        allow_h = h.get("access-control-allow-headers", "").lower()
        if code >= 400 or allow_o not in ("*", a.origin):
            raise RuntimeError(f"preflight HTTP {code}, Allow-Origin '{allow_o}'")
        missing = [x for x in ("x-m2m-ri", "x-m2m-origin") if x not in allow_h and allow_h != "*"]
        if missing:
            raise RuntimeError(f"Allow-Headers 에 {missing} 없음 ('{allow_h}')")
        return f"preflight OK (Allow-Origin {allow_o})"

    check("브라우저(freeboard) CORS 허용", cors, warn_only=True)

    def dashboard():
        p = os.path.join(HERE, "dashboard", "sound_home_freeboard.json")
        board = json.load(open(p, encoding="utf-8"))
        urls = [d["settings"]["url"] for d in board["datasources"]]
        wrong = [u for u in urls if not u.startswith(f"{base}/{a.cse}/{a.ae}/")]
        if wrong:
            raise RuntimeError(f"datasource 주소가 --mobius 와 다름: {wrong} (JSON 의 주소를 Mobius 주소로 바꿀 것)")
        if not os.path.exists(os.path.join(HERE, "freeboard", "index.html")):
            raise RuntimeError("freeboard/index.html 없음")
        return f"datasource {len(urls)}개, 위젯 {sum(len(p['widgets']) for p in board['panes'])}개"

    check("freeboard 대시보드 설정", dashboard)

    fails = results.count("FAIL")
    print(f"== 결과: PASS {results.count('PASS')}, WARN {results.count('WARN')}, FAIL {fails} ==")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
