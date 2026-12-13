# 파이 화면에서 할 일 (Tailscale 연결, 처음 한 번)

건물 와이파이는 기기끼리 직접 통신을 막을 수 있어서, 노트북과 파이를 Tailscale(인터넷을 거치는 사설 네트워크)로 잇는다.
노트북에는 Tailscale 이 설치되어 있다 (2026-12-13). 파이도 노트북과 같은 Tailscale 계정으로 로그인해야 한다.

## 1. 와이파이 연결

파이 데스크톱 오른쪽 위 네트워크 아이콘 -> 건물 와이파이 -> 비밀번호 입력.

## 2. 터미널에서 입력

```bash
sudo raspi-config nonint do_ssh 0
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
```

`sudo tailscale up`이 주소(`https://login.tailscale.com/a/...`)를 보여 주면 그 주소를 열어 노트북과 같은 계정으로 로그인한다.
파이 브라우저로 열어도 되고, 노트북 브라우저에 주소를 옮겨 적어도 된다.

## 3. 노트북에 알려 줄 값

```bash
tailscale ip -4
whoami
```

첫 줄(`100.`으로 시작하는 주소)과 사용자 이름을 노트북 쪽 Claude 에게 알려 준다.
노트북에서 `tailscale status`로도 파이가 보이므로, 사용자 이름만 알려 줘도 된다.

## 4. 노트북에서 키 등록 (파이 비밀번호 한 번)

```powershell
powershell -ExecutionPolicy Bypass -File remote\install_key.ps1 -HostName <파이 100.x 주소> -User <사용자 이름>
```

여기까지 하면 노트북에서 `ssh soundpi "명령"`이 비밀번호 없이 동작하고, 와이파이가 바뀌어도 같은 주소로 접속된다.

## 참고

- 파이의 Thyme 은 Mobius 주소로 노트북의 Tailscale 주소를 쓴다. 노트북에서 `tailscale ip -4`로 주소를 보고 넣는다:
  `ssh soundpi "~/sound-twin-home/remote/pi_setup.sh <노트북 100.x 주소>"`
- 노트북 Windows 방화벽에서 TCP 7579 인바운드를 허용해야 파이가 Mobius 에 붙는다.
- Tailscale 은 컴퓨터를 켜면 저절로 붙는다. 파이의 키가 만료되지 않게 하려면 Tailscale 관리 화면(login.tailscale.com -> Machines)에서 파이의 `Disable key expiry`를 고른다.
