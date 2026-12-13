# 저장소의 raspberrypi/ 폴더를 파이의 ~/sound-twin-home/raspberrypi 로 보낸다.
# 파이에서 만든 venv, node_modules, 모델 파일, 오늘 누적 횟수는 건드리지 않는다.
#   powershell -ExecutionPolicy Bypass -File remote\sync_to_pi.ps1
param([string]$Target = "soundpi")

$repo = Split-Path $PSScriptRoot -Parent
Push-Location $repo
try {
    # PowerShell 5.1 의 파이프는 바이너리를 깨뜨리므로 cmd 의 파이프로 tar 를 넘긴다.
    $excl = "--exclude=venv --exclude=node_modules --exclude=models --exclude=__pycache__ --exclude=stats_today.json*"
    cmd /c "tar -czf - $excl raspberrypi remote/pi_setup.sh remote/pi_run.sh remote/sound_probe.py | ssh $Target ""mkdir -p ~/sound-twin-home && tar -xzf - -C ~/sound-twin-home && find ~/sound-twin-home -name '*.sh' -exec chmod +x {} + && echo synced to ~/sound-twin-home"""
    if ($LASTEXITCODE -ne 0) { Write-Host "보내기 실패 (종료 코드 $LASTEXITCODE)"; exit 1 }
} finally {
    Pop-Location
}
