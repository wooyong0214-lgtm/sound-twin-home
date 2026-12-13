# 노트북의 공개키를 라즈베리파이에 한 번 등록한다. 파이 비밀번호를 한 번 묻는다 (사람이 직접 입력).
# 등록한 뒤에는 Claude Code 가 비밀번호 없이 ssh soundpi "명령" 으로 파이를 다룬다.
#   powershell -ExecutionPolicy Bypass -File remote\install_key.ps1 -HostName 192.168.137.50 -User pi
param(
    [Parameter(Mandatory = $true)][string]$HostName,
    [Parameter(Mandatory = $true)][string]$User
)

$key = Join-Path $env:USERPROFILE ".ssh\id_ed25519_soundpi"
if (-not (Test-Path "$key.pub")) {
    Write-Host "키가 없어 새로 만듭니다: $key"
    cmd /c "ssh-keygen -q -t ed25519 -N """" -C soundhome-laptop -f ""$key"""
}

& (Join-Path $PSScriptRoot "ssh_config.ps1") -HostName $HostName -User $User

Write-Host "파이 비밀번호를 입력하세요 ($User@$HostName)."
Get-Content "$key.pub" | ssh -o StrictHostKeyChecking=accept-new -o PubkeyAuthentication=no "$User@$HostName" "umask 077; mkdir -p ~/.ssh; cat >> ~/.ssh/authorized_keys; sort -u -o ~/.ssh/authorized_keys ~/.ssh/authorized_keys"
if ($LASTEXITCODE -ne 0) { Write-Host "등록 실패 (종료 코드 $LASTEXITCODE)"; exit 1 }

ssh -o BatchMode=yes soundpi "echo key login OK: `$(hostname) `$(uname -m)"
