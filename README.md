# image-library

Docker images for the zeish platform. Images are published to
[ghcr.io/zeishdev](https://github.com/orgs/zeishdev/packages).

## Images

| Image | Base | Description |
|-------|------|-------------|
| [`base`](images/base) | ubuntu:26.04 | Shared dev toolchain: Docker, version-switchable Go/Node/Python (`g`/`nvm`/`pyenv`), ripgrep/fzf/fd/gh/jq, filebrowser, Gemini CLI, **Chrome** (amd64) / Playwright Chromium (arm64), `zeish-chrome-cdp` helper. Not run standalone in practice — `desktop-x11` and `workstation` both build `FROM` it |
| [`agent-tools`](images/agent-tools) | scratch | Claude Code, Codex, Antigravity, Grok and OpenCode as a read-only bundle for `/opt/zeish/agent-tools`, released separately from the images that use it |
| [`docker`](images/docker) | ubuntu:26.04 | Docker CE, Buildx and the Compose plugin with `dockerd` started inside the microVM |
| [`desktop-x11`](images/desktop-x11) | `base` | X11 desktop with a dock: Xvfb/xfwm4/tint2/x11vnc over noVNC (`:6080`); `sandboxd` drives input/screenshot in-process over XTEST (no `desktop-agentd`, no Wayland). `zeish-chrome` visible-window/CDP launcher |
| [`t3os`](images/t3os) | `desktop-x11` | T3 Code on the desktop, with a screen of its own for each agent |
| [`ubuntu`](images/ubuntu) | ubuntu:26.04 | Base Ubuntu with SSH, user setup, and init |
| [`volume-server`](images/volume-server) | ubuntu:26.04 | NFS and SMB servers for a volume that several sandboxes share |
| [`workstation`](images/workstation) | `base` | Headless dev workstation — `base` plus sshd |

`desktop-x11` and `workstation` share the exact same toolchain (`base`) so a script
or agent that works in one works in the other; `desktop-x11` is just `base` with a
GUI bolted on.

### Agent browser (Arin / Playwright CDP)

`base` (and therefore `desktop-x11` / `workstation`) installs:

| Path | Role |
|------|------|
| `/usr/bin/google-chrome-stable` | Google Chrome (linux/amd64) |
| `/usr/local/bin/google-chrome-stable` | Playwright Chromium symlink (arm64) |
| `/usr/local/bin/zeish-chrome-cdp` | Starts Chrome with `--remote-debugging-port` (default **9222**) |

```sh
# Inside a running sandbox:
zeish-chrome-cdp 9222
# → prints STARTED when http://127.0.0.1:9222/json/version is ready
```

Arin (`@arin/harness` `ensureZeishBrowserCdp`) prefers this helper, then falls
back to the same binary paths. Edge templates should use the **desktop** image
and expose port **9222** for preview/CDP tunnels.

Both `zeish-chrome-cdp` and the desktop `zeish-chrome` launcher use
`ZEISH_EGRESS_PROXY` as Chrome's `--proxy-server` when Compute supplies it.
Chrome does not use `HTTP_PROXY` by itself. Loopback and `.internal` names
bypass the public proxy so local guest services and private names use
direct guest routes, subject to the host's network policy. The launchers
disable QUIC when a proxy is configured;
public HTTP and HTTPS requests go through the policy proxy. Arbitrary
`NO_PROXY` entries are not copied into Chrome's bypass list. Compute's
network enforcement remains responsible for denying protected addresses
and direct connections that would bypass an internet policy.

The shared proxy flag helper ships in `base`. Release `base` before
releasing `desktop-x11` with these launchers. A desktop using an older base
fails browser startup when `ZEISH_EGRESS_PROXY` is set and the helper is
missing. Changing the proxy environment requires restarting the browser;
policy changes at the existing proxy endpoint take effect on new requests.

## Building locally

Each image has a `Makefile` with standard targets.

```sh
# desktop-x11 and workstation are FROM ghcr.io/zeishdev/base:latest, so build
# base first (or `make base` from the repo root)
make -C images/base build

# Build a specific image
make -C images/desktop-x11 build

# Build and run the desktop image (opens on :6080)
make -C images/desktop-x11 run
```

Or use Docker Compose for the desktop image:

```sh
cd images/desktop-x11
docker compose up
```

Environment variables for the desktop image:

| Variable | Default | Description |
|----------|---------|-------------|
| `VNC_RESOLUTION` | `1280x720` | Display resolution |
| `VNC_DEPTH` | `24` | Color depth |
| `AUTH_ENABLED` | `false` | Enable JWT auth on the noVNC proxy |

## Releasing

Releases are tag-driven. Pushing a tag of the form `<image>/v<semver>` triggers
the [build workflow](.github/workflows/build.yml), which builds the image and
pushes the version tag to GHCR. A normal version (`v1.2.0`) also moves `latest`;
one with a suffix (`v1.2.0-rc.1`) doesn't, so use that for a test.

```sh
# Release desktop-x11 v1.2.0
git tag desktop-x11/v1.2.0
git push origin desktop-x11/v1.2.0

# Release ubuntu v1.0.0
git tag ubuntu/v1.0.0
git push origin ubuntu/v1.0.0
```

The workflow builds for all platforms listed in the image's `platform` file.

`desktop-x11` and `workstation` `FROM ghcr.io/zeishdev/base:latest` — release
`base` first (`git tag base/v1.0.0 && git push origin base/v1.0.0`) whenever
its Dockerfile changes, before re-releasing `desktop-x11`/`workstation`.

Images built from `base` have no agent CLIs of their own. The workflow adds
[`agent-tools`](images/agent-tools) to them as one extra layer and starts every
CLI on each platform. If one fails, nothing is tagged. A local `make build`
gives the image without the tools.

## Adding a new image

1. Create the image directory and Dockerfile:
   ```
   images/<name>/Dockerfile
   ```

2. Add a `platform` file listing the target architectures:
   ```sh
   echo "linux/amd64,linux/arm64" > images/<name>/platform
   ```

3. Tag a release to publish:
   ```sh
   git tag <name>/v1.0.0 && git push origin <name>/v1.0.0
   ```

No workflow changes needed — the build workflow picks up any image automatically
from the tag prefix.
