# 논문 보고서

수업의 샘플 논문 양식(`template_sample.hwp`)에 이 프로젝트 내용을 넣은 보고서다.

| 파일 | 내용 |
| --- | --- |
| `(기말고사)한신스카이_논문보고서_202578219_김우용.hwp` | 제출할 보고서 (한글이 저장한 파일) |
| `(기말고사)한신스카이_논문보고서_202578219_김우용.pdf` | 같은 내용의 PDF (한글이 저장) |
| `content.js` | 보고서 글, 표, 수식, 참고문헌 (고칠 때는 이 파일을 고친다) |
| `build_report.js` | 양식의 문단 서식을 복사해 `content.js` 내용으로 HWPX 를 만드는 스크립트 |
| `fix_hwpx.py` | HWPX 의 그림 크기 정보를 바로잡고, 지정한 문단 앞에서 단을 나눈다 |
| `to_hwp.ps1` | 한글(한컴오피스) 자동화로 HWPX 를 열어 HWP, PDF 로 저장하고 다시 열어 확인 |
| `figures/` | 그림 7개와 그 원본(`figures/src`: HTML 도식, 그림 생성 스크립트) |

다시 만들기 (Windows, 한컴오피스 한글 설치 필요):

```powershell
cd report
npm install
node build_report.js build\report.hwpx
python fix_hwpx.py build\report.hwpx
powershell -ExecutionPolicy Bypass -File to_hwp.ps1
```

rhwp 가 직접 쓴 HWP 파일은 한글에서 열리지 않는다 (아무것도 고치지 않고 다시 저장한 양식은 열림). HWPX 로 내보내면 열리므로, HWPX 를 한글로 열어 HWP 로 다시 저장한다.
HWPX 에서는 새로 넣은 그림에 양식 그림의 원본 크기가 남아 그림이 틀 안에서 작게 그려지므로 `fix_hwpx.py`로 고친다.
표와 그림 제목 문단의 "다음 문단과 함께"가 HWPX 에서 빠지므로 `fix_hwpx.py`가 다시 켠다. 그래도 갈라지는 곳이 있으면 뒤에 문단 첫 글자(예: "표 5.")를 주어 그 앞에서 단을 나눈다.

저자: 김우용 (202578219). 데모 영상(`youtube`)과 깃허브 저장소(`github`) 링크는 `content.js`에 있다.

4-5절과 표 5에 라즈베리파이 실기기에서 겪은 시행착오와 수정 내용을 정리했다 (근거는 저장소의 `TEST_REPORT.md`).
