#!/usr/bin/env bash
# 파이의 프로그램을 tmux 안에서 켜고 끄는 도구. SSH 연결이 끊겨도 프로그램은 계속 돈다.
# 노트북에서:  ssh soundpi "~/sound-twin-home/remote/pi_run.sh <명령>"
#
#   start thyme                    nCube-Thyme (TAS 3105)
#   start device [sound_alert 옵션] 소리, 제스처 디바이스. 카메라 창은 파이 화면(모니터나 VNC)에 뜬다
#   check [check_pi 옵션]           check_pi.py 실행 (바로 결과 출력)
#   send NAME 글자                  tmux 창에 글자 입력 (예: --simulate 일 때 send device doorbell)
#   log NAME [줄 수]                tmux 창의 최근 출력
#   stop NAME | stop all
#   status
set -uo pipefail

ROOT="$HOME/sound-twin-home/raspberrypi"
VENV_PY="$ROOT/device/venv/bin/python"

gui_env() {
    # SSH 로 켠 프로그램의 창을 파이 데스크톱에 띄운다 (Bookworm 이후 Wayland + Xwayland)
    local uid; uid="$(id -u)"
    echo "export DISPLAY=:0 XDG_RUNTIME_DIR=/run/user/$uid; if [ -S /run/user/$uid/wayland-0 ]; then export WAYLAND_DISPLAY=wayland-0; fi;"
}

cmd="${1:-status}"; shift || true
case "$cmd" in
    start)
        name="${1:?thyme 또는 device}"; shift || true
        tmux has-session -t "$name" 2>/dev/null && { echo "$name 은 이미 실행 중"; exit 0; }
        case "$name" in
            thyme)  tmux new-session -d -s thyme -c "$ROOT/nCube-Thyme" "node thyme.js 2>&1 | tee -a $ROOT/thyme.log" ;;
            device) tmux new-session -d -s device -c "$ROOT/device" "$(gui_env) $VENV_PY -u sound_alert.py $* 2>&1 | tee -a $ROOT/device.log" ;;
            *) echo "알 수 없는 이름: $name"; exit 1 ;;
        esac
        sleep 3; tmux capture-pane -pt "$name" | tail -15 ;;
    check)
        cd "$ROOT" && eval "$(gui_env)" && "$VENV_PY" check_pi.py "$@" ;;
    send)
        name="${1:?이름}"; shift; tmux send-keys -t "$name" "$*" Enter; sleep 1; tmux capture-pane -pt "$name" | tail -8 ;;
    log)
        tmux capture-pane -pt "${1:?이름}" -S -"${2:-40}" | tail -"${2:-40}" ;;
    stop)
        if [ "${1:-}" = all ]; then tmux kill-server 2>/dev/null; echo "모두 끔"
        else tmux send-keys -t "${1:?이름}" C-c 2>/dev/null; sleep 1; tmux kill-session -t "$1" 2>/dev/null; echo "$1 끔"; fi ;;
    status)
        tmux ls 2>/dev/null || echo "실행 중인 프로그램 없음"
        echo "IP: $(hostname -I)"; ;;
    *) sed -n '2,13p' "$0"; exit 1 ;;
esac
