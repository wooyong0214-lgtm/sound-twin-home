# ~/.ssh/config 에 라즈베리파이 접속 이름 soundpi 를 쓴다 (이 스크립트가 쓴 구간만 바꾼다).
#   powershell -ExecutionPolicy Bypass -File remote\ssh_config.ps1 -HostName 192.168.137.50 -User pi
param(
    [Parameter(Mandatory = $true)][string]$HostName,
    [Parameter(Mandatory = $true)][string]$User
)

$dir = Join-Path $env:USERPROFILE ".ssh"
$cfg = Join-Path $dir "config"
New-Item -ItemType Directory -Force $dir | Out-Null

$begin = "# >>> soundhome (remote/ssh_config.ps1)"
$end = "# <<< soundhome"
$block = @"
$begin
Host soundpi
    HostName $HostName
    User $User
    IdentityFile ~/.ssh/id_ed25519_soundpi
    IdentitiesOnly yes
    StrictHostKeyChecking accept-new
    ServerAliveInterval 15
    ConnectTimeout 8
$end
"@

$text = ""
if (Test-Path $cfg) { $text = [IO.File]::ReadAllText($cfg) }
$pattern = "(?s)" + [regex]::Escape($begin) + ".*?" + [regex]::Escape($end) + "\r?\n?"
$text = [regex]::Replace($text, $pattern, "")
if ($text -and -not $text.EndsWith("`n")) { $text += "`n" }
$text += $block + "`n"
[IO.File]::WriteAllText($cfg, $text, (New-Object Text.UTF8Encoding $false))
Write-Host "~/.ssh/config: soundpi -> $User@$HostName"
