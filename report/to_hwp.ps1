# build_report.js 가 만든 HWPX 를 한글(한컴오피스)로 열어 HWP 와 PDF 로 다시 저장한다.
# rhwp 가 직접 쓴 HWP 는 한글에서 열리지 않아 (HWPX 는 열림) 한글이 저장한 파일을 제출본으로 쓴다.
#   powershell -ExecutionPolicy Bypass -File to_hwp.ps1
param(
    [string]$Hwpx = "$PSScriptRoot\build\report.hwpx",
    [string]$Hwp = "$PSScriptRoot\(기말고사)한신스카이_논문보고서_202578219_김우용.hwp",
    [string]$Pdf = "$PSScriptRoot\(기말고사)한신스카이_논문보고서_202578219_김우용.pdf"
)
$ErrorActionPreference = "Stop"
$app = New-Object -ComObject HWPFrame.HwpObject
try {
    if (-not $app.Open($Hwpx, "HWPX", "forceopen:true")) { throw "한글에서 열지 못함: $Hwpx" }
    if (-not $app.SaveAs($Hwp, "HWP", "")) { throw "HWP 저장 실패" }
    if (-not $app.SaveAs($Pdf, "PDF", "")) { throw "PDF 저장 실패" }
    "saved $Hwp, $Pdf (pages $($app.PageCount))"
} finally {
    $app.Clear(1)
    $app.Quit()
}
# 저장한 HWP 를 다시 열어 확인 (바로 다시 띄우면 한글이 RPC 오류를 낼 때가 있어 잠시 기다림)
Start-Sleep -Seconds 3
$chk = New-Object -ComObject HWPFrame.HwpObject
try {
    $ok = $chk.Open($Hwp, "HWP", "forceopen:true")
    "reopen hwp: $ok (pages $($chk.PageCount))"
} finally {
    $chk.Clear(1)
    $chk.Quit()
}


