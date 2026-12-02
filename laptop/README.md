# 노트북 환경 (IoT 서버와 모니터링)

노트북에서는 Mobius 서버, 리소스브라우저, freeboard 대시보드를 실행한다.
Mobius 와 리소스브라우저는 수업에서 받은 것을 쓰며 이 폴더에는 들어 있지 않다.

| 경로 | 역할 |
| --- | --- |
| `freeboard/` | 제공된 freeboard (수정 없음) |
| `dashboard/sound_home_freeboard.json` | Mobius 의 `alert`, `sound`, `stats` 최신값을 보여 주는 대시보드 설정 |
| `check_laptop.py` | 이 환경 점검 스크립트 (파이썬 표준 라이브러리만 사용) |

## 1. Mobius 서버

수업 안내대로 Mobius 를 실행한다 (기본 포트 7579, CSEBase 이름 `Mobius`).
라즈베리파이가 접속할 수 있도록 방화벽에서 7579 포트를 연다.
노트북의 IP(`ipconfig` / `ifconfig`)를 라즈베리파이 `nCube-Thyme/conf.js`의 `cse.host`에 넣는다.

라즈베리파이에서 `node thyme.js`를 실행한 뒤 점검한다.

```bash
python3 laptop/check_laptop.py --mobius http://127.0.0.1:7579
```

Mobius 응답, AE `SoundHome`, 컨테이너 3개와 최신값, 브라우저 CORS 허용, 대시보드 설정을 차례로 확인한다.

## 2. 리소스브라우저

리소스브라우저를 Mobius 에 연결하고 `Mobius > SoundHome > sound / alert / stats`가 보이는지 확인한다.
데모 영상에서는 `alert`의 최신 cin 이 바뀌는 장면을 보여 준다.

## 3. freeboard 대시보드

1. `dashboard/sound_home_freeboard.json` 안의 `http://127.0.0.1:7579`는 노트북에서 열 때 그대로 둔다.
   다른 기기에서 열면 노트북 IP로 바꾼다.
2. `freeboard/index.html`을 크롬으로 열고 `LOAD FREEBOARD`로 위 JSON 을 불러온다.
3. 크롬이 로컬 네트워크 접근 허용을 물으면 허용한다.

화면: 현재 알림(상태 표시등, 소리와 장소, 중요도와 경보 단계, 상태, 발생 시각),
마지막으로 인식한 소리(신뢰도 게이지, 표시할 방), 누적 기록(미확인 알림 수, 소리별 횟수 막대).
