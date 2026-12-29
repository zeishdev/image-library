# t3os for Zeish

An Ubuntu 26.04 sandbox based on the
[t3os v0.0.8 setup](https://github.com/pingdotgg/t3os/releases/tag/v0.0.8).
It includes T3 Code, Codex, Claude Code, and the Zeish desktop stack. The
image supports Linux amd64 and arm64.

## Sign in

Open the sandbox's Zeish terminal and run the command for your account.

| Provider | Command |
| --- | --- |
| ChatGPT | `codex login --device-auth` |
| Claude | `claude auth login` |

Open the provider's link in your browser and complete the sign-in. Codex
device login must be enabled in your ChatGPT account or workspace settings.
Use `codex login status` or `claude auth status` to check your sign-in.
Sign out before sharing a snapshot or fork of an authenticated sandbox.

## Agent screens

The included `zeish_screen` MCP tools open a Zeish desktop session on first
use. Each agent session gets an owner-scoped display with its own X server,
window manager and VNC socket. Use `screen_info` to find its display name,
then use the tools to launch apps, take screenshots or drive the mouse and
keyboard. A screen closes when its MCP process shuts down normally. The
Zeish SDK can also open its own fork sessions using the same broker.

Use the Zeish desktop viewer for the primary screen (`d1`). To open an
agent's private screen in a native VNC client, relay its socket over Zeish
SSH. Run this on your computer with `socat` and `zeishctl` installed. Set
`SANDBOX_ID` to your sandbox ID and `SCREEN` to the name from `screen_info`.

```sh
socat TCP-LISTEN:5902,bind=127.0.0.1,reuseaddr \
  "EXEC:zeishctl sandboxes ssh ${SANDBOX_ID} -- -T t3os-vnc ${SCREEN}"
```

Connect the viewer to `vnc://127.0.0.1:5902`. The relay ends when the viewer
disconnects. The sandbox has no raw VNC ingress. T3 Code and noVNC bind
to guest loopback, and Zeish authenticates desktop viewer and SSH access.

## Build

Run from the image-library root.

```sh
docker build --tag zeish-t3os:local images/t3os
```

Run the image in a Zeish sandbox to exercise its desktop broker and VNC.
