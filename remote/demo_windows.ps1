# 데모 촬영용 노트북 화면 배치 (DEMO_SCRIPT.md 1절)
#   왼쪽 위: 비움 (편집에서 휴대폰으로 찍은 파이 카메라 창을 올림)
#   오른쪽 위: Minecraft 클라이언트
#   왼쪽 아래: 파이 디바이스 기록(위), 파이 Thyme 기록(아래)
#   오른쪽 아래: 리소스브라우저
# 사용: powershell -ExecutionPolicy Bypass -File remote\demo_windows.ps1          (기록 창을 열고 배치)
#       powershell -ExecutionPolicy Bypass -File remote\demo_windows.ps1 -NoLogs  (배치만 다시)
param([switch]$NoLogs)

Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class DemoWin {
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int hgt, uint flags);
    [DllImport("user32.dll")] public static extern bool ShowWindowAsync(IntPtr h, int cmd);
}
"@
[DemoWin]::SetProcessDPIAware() | Out-Null
Add-Type -AssemblyName System.Windows.Forms
$wa = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea
$W = [int]($wa.Width / 2); $H = [int]($wa.Height / 2)

function Start-LogWindow($title, $remoteCmd) {
    $already = Get-Process conhost, powershell -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -eq $title }
    if ($already) { return }
    $cmd = "`$Host.UI.RawUI.WindowTitle = '$title'; ssh soundpi '$remoteCmd'"
    Start-Process conhost.exe -ArgumentList "powershell -NoProfile -NoExit -Command $cmd"
}

if (-not $NoLogs) {
    Start-LogWindow "Pi device log" "tail -n 15 -f ~/sound-twin-home/raspberrypi/device.log"
    Start-LogWindow "Pi Thyme log" "tail -n 15 -f ~/sound-twin-home/raspberrypi/thyme.log"
    Start-Sleep 3
}

function Move-Win($proc, $x, $y, $w, $h) {
    if (-not $proc) { return $false }
    $hwnd = $proc.MainWindowHandle
    # 최소화, 최대화를 풀고 (다른 프로세스의 창은 ShowWindow 로는 최소화가 풀리지 않아 Async 를 씀)
    [DemoWin]::ShowWindowAsync($hwnd, 9) | Out-Null
    Start-Sleep -Milliseconds 400
    [DemoWin]::SetWindowPos($hwnd, [IntPtr]::Zero, $x, $y, $w, $h, 0x0040) | Out-Null
    return $true
}

$x0 = $wa.X; $y0 = $wa.Y
$mc   = Get-Process javaw -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -like "Minecraft*" } | Select-Object -First 1
$res  = Get-Process resBrowser-desktop -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
$dev  = Get-Process powershell -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -eq "Pi device log" } | Select-Object -First 1
$thy  = Get-Process powershell -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -eq "Pi Thyme log" } | Select-Object -First 1
if (-not $dev) { $dev = Get-Process conhost -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -eq "Pi device log" } | Select-Object -First 1 }
if (-not $thy) { $thy = Get-Process conhost -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -eq "Pi Thyme log" } | Select-Object -First 1 }

"Minecraft    : " + (Move-Win $mc  ($x0 + $W) $y0 $W $H)
"Device log   : " + (Move-Win $dev $x0 ($y0 + $H) $W ([int]($H / 2)))
"Thyme log    : " + (Move-Win $thy $x0 ($y0 + $H + [int]($H / 2)) $W ([int]($H / 2)))
"ResBrowser   : " + (Move-Win $res ($x0 + $W) ($y0 + $H) $W $H)
"screen ${W}x${H} per quadrant (False = 창을 못 찾음, Minecraft 가 전체 화면이면 F11 로 풀고 다시 실행)"
