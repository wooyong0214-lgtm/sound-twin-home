"""Mobius(oneM2M) 최신 contentInstance 조회."""

import json
import uuid

import requests


class MobiusClient:
    def __init__(self, base_url="http://127.0.0.1:7579", cse="Mobius", ae="SoundHome",
                 origin="SSoundHomeViewer", timeout=2.0):
        self.base = base_url.rstrip("/")
        self.cse = cse
        self.ae = ae
        self.origin = origin
        self.timeout = timeout
        self.session = requests.Session()

    def latest(self, container):
        """/<cse>/<ae>/<container>/la 를 조회해 (ri, con) 을 돌려준다. 없으면 (None, None)."""
        url = f"{self.base}/{self.cse}/{self.ae}/{container}/la"
        headers = {
            "Accept": "application/json",
            "X-M2M-RI": "req-" + uuid.uuid4().hex[:12],
            "X-M2M-Origin": self.origin,
        }
        r = self.session.get(url, headers=headers, timeout=self.timeout)
        if r.status_code == 404:
            return None, None
        r.raise_for_status()
        cin = r.json().get("m2m:cin", {})
        con = cin.get("con")
        if isinstance(con, str):  # 문자열로 저장된 JSON 도 받아 준다
            try:
                con = json.loads(con)
            except ValueError:
                pass
        return cin.get("ri") or cin.get("ct"), con
