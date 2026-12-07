# 논문 보고서

수업의 샘플 논문 양식(`template_sample.hwp`)에 이 프로젝트 내용을 넣은 보고서다.

| 파일 | 내용 |
| --- | --- |
| `소리알림_디지털트윈_논문보고서.hwp` | 완성된 보고서 (한글에서 열어 PDF 로 저장해 제출) |
| `content.js` | 보고서 글, 표, 수식, 참고문헌 (고칠 때는 이 파일을 고친다) |
| `build_report.js` | 양식의 문단 서식을 복사해 `content.js` 내용으로 HWP 를 만드는 스크립트 |
| `figures/` | 그림 7개와 그 원본(`figures/src`: HTML 도식, 그림 생성 스크립트) |

다시 만들기:

```bash
cd report
npm install
node build_report.js
```

제출 전에 채울 곳: 저자 이름(`content.js`의 `authors`), 데모 유튜브 링크(`youtube`), 소스코드 깃허브 링크(`github`).
