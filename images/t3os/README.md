# t3os for Zeish

The Zeish desktop with [T3 Code](https://github.com/pingdotgg/t3code) and a
screen of its own for each agent, after the
[t3os v0.0.8 setup](https://github.com/pingdotgg/t3os/releases/tag/v0.0.8).
Claude Code, Codex, OpenCode, Grok and Antigravity come with
[`desktop-x11`](../desktop-x11). It runs on Linux amd64 and arm64.

T3 Code listens on `127.0.0.1:3773`. The T3 Code app reaches it over SSH.

## Sign in

Run the command for your account in the sandbox's terminal, or over SSH. T3
Code uses the same sign-in.

| Provider | Command |
| --- | --- |
| Claude | `claude auth login` |
| ChatGPT | `codex login --device-auth` |

Codex device login must be on in your ChatGPT account or workspace settings.
Sign out before you share a snapshot or a fork of the sandbox.

## Agent screens

Claude Code, Codex and OpenCode have the `zeish_screen` tools
([`screen.mjs`](screen.mjs)), with which they open a browser or another program,
take screenshots, and use the mouse and keyboard. The first tool call opens a
1280x800 screen for that agent alone. It closes when the agent's session ends.

The Zeish desktop viewer shows the main screen, `d1`. To watch an agent's
screen, ask the agent for its name. Screen `d2` is on port 6082, `d3` on 6083,
and so on:

```sh
zeishctl sandboxes connect SANDBOX_ID   # prints the SSH name of the sandbox
ssh -N -L 6082:127.0.0.1:6082 SSH_NAME
```

Then open <http://localhost:6082/vnc.html>.

| Agent | Where it finds the tools |
| --- | --- |
| Claude Code | `/etc/zeish/claude-mcp.json`, passed by `bin/claude` |
| Codex | `/etc/codex/config.toml` |
| OpenCode | `/etc/opencode/opencode.json` |

## Build

```sh
make t3os
```

The screens need `sandboxd`, so try them in a Zeish sandbox.
