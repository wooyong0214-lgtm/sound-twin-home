# 노트북과 같은 네트워크(와이파이, Windows 모바일 핫스폿)에서 라즈베리파이를 찾는다.
#   powershell -ExecutionPolicy Bypass -File remote\find_pi.ps1
#   powershell -ExecutionPolicy Bypass -File remote\find_pi.ps1 -User pi -Save   # 찾은 주소를 ~/.ssh/config 의 soundpi 로 저장
# 라즈베리파이 재단 MAC 앞자리로 고르고, SSH(22) 포트가 열렸는지 함께 본다.
# raspberrypi.local 같은 이름은 쓰지 않는다 (이 노트북의 DNS 가 없는 이름을 외부 주소로 돌려보내는 것을 확인함).
param(
    [string]$User = "",
    [switch]$Save
)

$ErrorActionPreference = "Stop"
$PiOui = '^(b8-27-eb|dc-a6-32|e4-5f-01|28-cd-c1|2c-cf-67|d8-3a-dd|88-a2-9e)'

$nets = Get-NetIPAddress -AddressFamily IPv4 |
    Where-Object { $_.PrefixLength -ge 24 -and $_.IPAddress -notmatch '^(127\.|169\.254\.)' }
if (-not $nets) { Write-Host "IPv4 네트워크가 없습니다."; exit 1 }

foreach ($n in $nets) {
    $base = ($n.IPAddress -split '\.')[0..2] -join '.'
    Write-Host "검색: $($n.InterfaceAlias) $base.0/24 (이 노트북 $($n.IPAddress))"
    $tasks = 1..254 | ForEach-Object { (New-Object System.Net.NetworkInformation.Ping).SendPingAsync("$base.$_", 500) }
    try { [Threading.Tasks.Task]::WaitAll($tasks) } catch {}
}
Start-Sleep -Milliseconds 500

function Test-Port($ip, $port) {
    $c = New-Object System.Net.Sockets.TcpClient
    try { return $c.ConnectAsync($ip, $port).Wait(700) -and $c.Connected } catch { return $false } finally { $c.Close() }
}

$found = @()
foreach ($n in $nets) {
    Get-NetNeighbor -AddressFamily IPv4 -InterfaceIndex $n.InterfaceIndex -ErrorAction SilentlyContinue |
        Where-Object { $_.LinkLayerAddress -match $PiOui -and $_.State -ne 'Unreachable' } |
        ForEach-Object {
            $ssh = Test-Port $_.IPAddress 22
            $found += [pscustomobject]@{ IP = $_.IPAddress; MAC = $_.LinkLayerAddress; SSH = $ssh; Via = $n.InterfaceAlias }
        }
}

if (-not $found) {
    Write-Host ""
    Write-Host "라즈베리파이를 찾지 못했습니다. 파이가 켜져 있고 이 노트북과 같은 네트워크(권장: 노트북 모바일 핫스폿)에 붙었는지 확인하세요."
    Write-Host "건물 공용 와이파이는 기기끼리 통신을 막는 경우가 많습니다."
    exit 1
}
$found | Format-Table -AutoSize

$pick = $found | Where-Object SSH | Select-Object -First 1
if (-not $pick) { Write-Host "SSH(22) 가 닫혀 있습니다. 파이에서 SSH 를 켜세요 (sudo raspi-config nonint do_ssh 0)."; exit 1 }

if ($Save) {
    if (-not $User) { Write-Host "-User 로 파이 사용자 이름을 주세요."; exit 1 }
    & (Join-Path $PSScriptRoot "ssh_config.ps1") -HostName $pick.IP -User $User
}
