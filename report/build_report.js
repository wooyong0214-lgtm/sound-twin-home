// 샘플 논문 양식(template_sample.hwp)의 서식을 그대로 써서 content.js 의 내용으로 보고서 HWP 를 만든다.
//   cd report && npm install && node build_report.js
// 샘플의 제목, 본문, 그림, 표, 수식, 참고문헌 문단을 복사해 쓰므로 글꼴과 문단 모양이 양식과 같다.

const fs = require("fs");
const path = require("path");
const { getRhwpCore } = require("k-skill-rhwp/src/wasm-init");
const C = require("./content.js");

const HERE = __dirname;
const IN = path.join(HERE, "template_sample.hwp");
const OUT = process.argv[2] || path.join(HERE, "build", "report.hwpx");

// 샘플 양식의 문단 번호 (template_sample.hwp 기준)
const T = { BODY: 23, EMPTY: 22, H1: 49, H2: 51, FIG: [38, 41], TBL: [147, 150], EQ: 33,
            REFS_HEAD: 194, REF0: 196, REF_LAST: 207, REF_NARROW: [199, 202, 206], YT: 211, GH: 214, BODY_FROM: 16, BODY_TO: 193 };
const BLACK = JSON.stringify({ textColor: "#000000" });

function ok(r, what) {
  const j = typeof r === "string" ? JSON.parse(r) : r;
  if (j && j.ok === false) throw new Error(what + ": " + r);
  return j;
}

function pngSize(buf) {
  return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20) };
}

(async () => {
  const core = await getRhwpCore();
  const d = new core.HwpDocument(new Uint8Array(fs.readFileSync(IN)));
  const tpl = new core.HwpDocument(new Uint8Array(fs.readFileSync(IN)));   // 문단 모양을 읽어 올 원본
  const tplPara = {};
  function fixPara(p, t, extra) {
    // 붙여 넣으면 첫 문단이 앞 문단과 합쳐져 문단 모양이 바뀌므로, 양식 문단의 모양을 다시 입힌다
    if (!(t in tplPara)) {
      const props = JSON.parse(tpl.getParaPropertiesAt(0, t));
      delete props.paraShapeId;
      // 읽을 때는 pt, 쓸 때는 문단 모양 내부 단위(1pt 당 150, 시험으로 확인)
      for (const k of ["marginLeft", "marginRight", "indent", "spacingBefore", "spacingAfter"]) props[k] = Math.round(props[k] * 150);
      tplPara[t] = JSON.stringify(props);
    }
    ok(d.applyParaFormat(0, p, tplPara[t]), "para fmt " + p);
    if (extra) ok(d.applyParaFormat(0, p, JSON.stringify(extra)), "para extra " + p);
  }

  const len = (p) => d.getParagraphLength(0, p);
  function setText(p, text, from = 0, props = null) {
    const L = len(p);
    if (L > from) ok(d.deleteText(0, p, from, L - from), "del " + p);
    ok(d.insertText(0, p, from, text), "ins " + p);
    ok(d.applyCharFormat(0, p, from, from + text.length, props || BLACK), "fmt " + p);
  }
  function setCaption(p, prefix, text) {
    setText(p, prefix + text);
    ok(d.applyCharFormat(0, p, 0, prefix.length, JSON.stringify({ textColor: "#000000", bold: true })), "cap");
    ok(d.applyCharFormat(0, p, prefix.length, prefix.length + text.length,
      JSON.stringify({ textColor: "#000000", bold: false })), "cap");
  }

  // ---------------------------------------------------------------- 앞부분, 참고문헌, 링크, 머리말
  setText(1, C.titleKo);
  setText(2, C.titleEn);
  setText(5, C.authors);
  ok(d.applyCharFormat(0, 6, 0, len(6), BLACK), "affil color");
  ok(d.applyCharFormat(0, 8, 0, len(8), BLACK), "abstract head color");
  setText(9, C.abstract);
  const kw = d.getTextRange(0, 11, 0, len(11));
  const kwFrom = kw.indexOf(":") + 2;
  setText(11, C.keywords, kwFrom, JSON.stringify({ textColor: "#000000", bold: false }));
  ok(d.applyCharFormat(0, 14, 0, len(14), BLACK), "h1 color");

  // 링크와 참고문헌은 뒤에서부터 (앞 번호가 바뀌지 않게)
  setText(T.GH, C.github);
  setText(T.YT, C.youtube);
  // 샘플 참고문헌 가운데 글자 폭을 줄인 문단([4], [7], [10])은 지우고, 보통 문단을 나눠 개수를 맞춘다
  for (const p of T.REF_NARROW.slice().sort((x, y) => y - x)) ok(d.deleteParagraph(0, p), "del narrow ref");
  let nRef = T.REF_LAST - T.REF0 + 1 - T.REF_NARROW.length;
  while (nRef > C.references.length) { ok(d.deleteParagraph(0, T.REF0 + nRef - 1), "del ref"); nRef--; }
  while (nRef < C.references.length) {
    const last = T.REF0 + nRef - 1;
    ok(d.splitParagraph(0, last, len(last)), "split ref");
    nRef++;
  }
  for (let i = 0; i < C.references.length; i++) {
    setText(T.REF0 + i, C.references[i]);
    // 나눠서 만든 참고문헌 문단은 양쪽 정렬이라 긴 주소 앞줄의 글자 사이가 벌어지므로 왼쪽 정렬로 맞춘다
    ok(d.applyParaFormat(0, T.REF0 + i, JSON.stringify({ alignment: "left" })), "ref align");
  }
  ok(d.applyCharFormat(0, T.REFS_HEAD, 0, len(T.REFS_HEAD), BLACK), "refs head");

  // 홀수 쪽 머리말 = 논문 제목
  const hf = JSON.parse(d.getHeaderFooter(0, true, 2));
  const hlen = hf.text.split("\n")[0].length;
  ok(d.deleteTextInHeaderFooter(0, true, 2, 0, 0, hlen), "hf del");
  ok(d.insertTextInHeaderFooter(0, true, 2, 0, 0, C.titleKo), "hf ins");

  // ---------------------------------------------------------------- 본문 조립 (참고문헌 제목 앞에 붙이고 나중에 원래 본문을 지운다)
  let ins = T.REFS_HEAD;
  let nFig = 0, nTbl = 0;
  const tblRowH = JSON.parse(d.getCellProperties(0, T.TBL[1] - 1, 0, 2)).height;

  function paste(from, to) {
    ok(d.copySelection(0, from, 0, to, 0), "copy");
    const start = ins;
    ins = ok(d.pasteInternal(0, ins, 0), "paste").paraIdx;
    if (ins - start !== to - from) throw new Error(`paste ${from}-${to}: ${ins - start} paragraphs`);
    for (let i = 0; i < to - from; i++) fixPara(start + i, from + i);
    return start;
  }

  for (const blk of C.body) {
    const kind = blk[0];
    if (kind === "E") {
      paste(T.EMPTY, T.EMPTY + 1);
    } else if (kind === "P" || kind === "H1" || kind === "H2") {
      const p = paste(T[kind === "P" ? "BODY" : kind], T[kind === "P" ? "BODY" : kind] + 1);
      setText(p, blk[1]);
    } else if (kind === "FIG") {
      const [, file, width, ko, en] = blk;
      const p = paste(T.FIG[0], T.FIG[1]);
      const buf = fs.readFileSync(path.join(HERE, file));
      const { w, h } = pngSize(buf);
      ok(d.assignPictureImage(0, p, "", 0, new Uint8Array(buf), w, h, "png"), "img");
      ok(d.setPictureProperties(0, p, 0, JSON.stringify({ width: width, height: Math.round(width * h / w) })), "img size");
      // 그림 크기가 바뀐 줄 높이를 다시 계산하게 한다
      ok(d.insertText(0, p, len(p), "x"), "touch");
      ok(d.deleteText(0, p, len(p) - 1, 1), "untouch");
      // 그림, 한글 캡션은 다음 문단과 같은 쪽에 둔다
      fixPara(p, T.FIG[0], { keepWithNext: true });
      fixPara(p + 1, T.FIG[0] + 1, { keepWithNext: true });
      nFig++;
      setCaption(p + 1, `그림 ${nFig}. `, ko);
      setCaption(p + 2, `Fig. ${nFig}. `, en);
    } else if (kind === "TBL") {
      const [, ko, en, rows] = blk;
      const ratios = rows[0];
      const data = rows.slice(1);
      const R = data.length, Cn = ratios.length;
      const p = paste(T.TBL[0], T.TBL[1]);
      nTbl++;
      setCaption(p, `표 ${nTbl}. `, ko);
      setCaption(p + 1, `Table ${nTbl}. `, en);
      fixPara(p, T.TBL[0], { keepWithNext: true });
      fixPara(p + 1, T.TBL[0] + 1, { keepWithNext: true });
      const tp = p + 2;
      ok(d.setTableProperties(0, tp, 0, JSON.stringify({ pageBreak: 0 })), "tbl no split");   // 쪽 경계에서 나누지 않음
      for (let c = 2; c < Cn; c++) ok(d.insertTableColumn(0, tp, 0, c - 1, true), "col");
      for (let r = 2; r < R; r++) ok(d.insertTableRow(0, tp, 0, r - 1, true), "row");
      const dims = JSON.parse(d.getTableDimensions(0, tp, 0));
      if (dims.rowCount !== R || dims.colCount !== Cn) throw new Error("table dims " + JSON.stringify(dims));
      const total = JSON.parse(tpl.getTableProperties(0, T.TBL[1] - 1, 0)).tableWidth;
      for (let r = 0; r < R; r++) {
        let maxLines = 1;
        for (let c = 0; c < Cn; c++) {
          const cell = r * Cn + c;
          const n = d.getCellParagraphCount(0, tp, 0, cell);
          const L = d.getCellParagraphLength(0, tp, 0, cell, n - 1);
          ok(d.deleteRangeInCell(0, tp, 0, cell, 0, 0, n - 1, L), "cell del");
          ok(d.insertTextInCell(0, tp, 0, cell, 0, 0, data[r][c]), "cell ins");
          ok(d.applyCharFormatInCell(0, tp, 0, cell, 0, 0, data[r][c].length, BLACK), "cell fmt");
          ok(d.setCellProperties(0, tp, 0, cell, JSON.stringify({ width: Math.round(total * ratios[c]) })), "cell w");
        }
        for (let c = 0; c < Cn; c++) {
          const cell = r * Cn + c;
          const li = JSON.parse(d.getLineInfoInCell(0, tp, 0, cell, 0, data[r][c].length));
          maxLines = Math.max(maxLines, li.lineCount);
        }
        for (let c = 0; c < Cn; c++) {
          ok(d.setCellProperties(0, tp, 0, r * Cn + c, JSON.stringify({ height: Math.round(tblRowH * (1 + (maxLines - 1) * 1.3)) })), "cell h");
        }
      }
    } else if (kind === "EQ") {
      const [, script, num] = blk;
      const p = paste(T.EQ, T.EQ + 1);
      ok(d.deleteEquationControl(0, p, 0), "eq del");
      if (len(p) > 0) ok(d.deleteText(0, p, 0, len(p)), "eq txt del");
      // 양식처럼 [수식][공백...][(번호)] 를 오른쪽 정렬 문단에 둔다. 공백은 한 줄을 넘지 않을 만큼 넣는다.
      ok(d.insertText(0, p, 0, `    (${num})`), "eq num");
      d.insertEquation(0, p, 0, script, 1000, 0);
      const start = 0;
      ok(d.applyCharFormat(0, p, start, len(p), BLACK), "eq color");
    } else {
      throw new Error("unknown block " + kind);
    }
  }

  // 붙여 넣을 때마다 참고문헌 제목 문단에 개체(그림, 표, 수식) 사본이 따라 들어오므로 지우고 문단 모양을 되돌린다
  for (;;) {
    const pos = JSON.parse(d.getControlTextPositions(0, ins));
    if (!pos.length) break;
    const idx = pos.length - 1;
    let done = false;
    for (const del of ["deletePictureControl", "deleteTableControl", "deleteEquationControl", "deleteShapeControl"]) {
      try { if (JSON.parse(d[del](0, ins, idx)).ok !== false) { done = true; break; } } catch (e) { /* 다른 종류 */ }
    }
    if (!done) throw new Error("cannot delete control " + idx + " in " + ins);
  }
  fixPara(ins, T.REFS_HEAD);
  // ---------------------------------------------------------------- 샘플의 원래 본문 지우기 (Ⅰ. 서론 제목과 머리말 문단은 남긴다)
  for (let p = T.BODY_TO; p >= T.BODY_FROM; p--) ok(d.deleteParagraph(0, p), "del body " + p);

  // 모든 문단의 줄 높이를 다시 계산하게 한다 (붙여 넣은 문단에 남은 이전 줄 정보 정리)
  for (let p = 0; p < d.getParagraphCount(0); p++) {
    ok(d.insertText(0, p, len(p), "x"), "touch " + p);
    ok(d.deleteText(0, p, len(p) - 1, 1), "untouch " + p);
  }
  fs.writeFileSync(OUT, Buffer.from(/\.hwpx$/i.test(OUT) ? d.exportHwpx() : d.exportHwp()));
  console.log("saved", OUT, "pages", d.pageCount(), "figures", nFig, "tables", nTbl);
})().catch((e) => { console.error(e); process.exit(1); });
