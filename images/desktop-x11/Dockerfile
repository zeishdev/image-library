FROM ghcr.io/zeishdev/base:latest

ARG DEBIAN_FRONTEND=noninteractive

# DISPLAY/VNC_* are read by the supervisord units and by `zeish-chrome`
# (CDP port = 9222 + <display-number>, so :1 -> 9223). Raw VNC has no
# port, only VNC_SOCKET; PROXY_PORT (noVNC/websockify) is the single way in.
ENV DISPLAY=:1 \
    VNC_SOCKET=/run/zeish/vnc.sock \
    PROXY_PORT=6080 \
    VNC_RESOLUTION=1280x800 \
    VNC_DEPTH=24 \
    XDG_RUNTIME_DIR=/run/user/1000 \
    XAUTHORITY=/run/zeish/Xauthority

# No `USER` directive: base already never sets one, and everything below runs
# as the implicit-root default. See base/Dockerfile for why an explicit baked
# Config.User (even "root") breaks the initd workload exec path.

# ── X11 desktop stack ────────────────────────────────────────────────────────
# Xvfb is the headless X server; xfwm4 is a minimal stand-alone window manager
# (no session manager — this is an agent-driven surface, not a human login);
# tint2 is the dock and hsetroot paints the wallpaper; x11vnc captures :1 over
# RFB and feeds the same websockify/noVNC path the retired desktop image used,
# so proxyd auth stays untouched.
#
#   x11-utils      → xdpyinfo, the "is :1 up yet?" probe every unit waits on
#   x11-xserver-utils → xset/xrdb/xsetroot
#   xclip          → sandboxd's clipboard get/set shells out to this
#   xkb-data       → keymap tables XTEST keycode translation needs
#   dbus-x11       → dbus-launch + a session bus for GTK app state
RUN apt-get update && apt-get upgrade -y && apt-get install -y --no-install-recommends \
        xvfb \
        xfwm4 \
        xfce4-terminal \
        thunar \
        tint2 \
        hsetroot \
        x11vnc \
        python3-websockify \
        x11-xserver-utils \
        x11-utils \
        xauth \
        xclip \
        xkb-data \
        dbus \
        dbus-x11 \
        fonts-liberation \
        fonts-dejavu-core \
        fonts-noto \
        fonts-noto-color-emoji \
        supervisor \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# ── noVNC (zeishdev fork, zeish-desktop branch) ─────────────────────────────
# Pinned to a commit, not the branch tip: GH Actions' layer cache (type=gha)
# keys on this instruction's literal text, so `--branch zeish-desktop` alone
# would keep serving a stale clone from cache forever after the fork moves —
# bump this SHA whenever zeish-desktop gets new commits that need to ship.
# Same SHA as ./Dockerfile.slim. desktop.html is the viewer that reconnects by
# itself; noVNC's own page stays available at vnc.html.
RUN git clone https://github.com/zeishdev/noVNC.git /opt/novnc && \
    git -C /opt/novnc checkout 5e7cdc607232d55720aee8f5aded501fa0d67193 && \
    ln -sf /opt/novnc/desktop.html /opt/novnc/index.html

# ── VS Code (Microsoft's official build, not VSCodium) ───────────────────────
RUN wget -qO- https://packages.microsoft.com/keys/microsoft.asc \
        | gpg --dearmor > /usr/share/keyrings/microsoft.gpg \
    && echo "deb [arch=amd64,arm64 signed-by=/usr/share/keyrings/microsoft.gpg] https://packages.microsoft.com/repos/code stable main" \
        > /etc/apt/sources.list.d/vscode.list \
    && apt-get update && apt-get install -y --no-install-recommends code \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# ── Default browser (arch-dependent — see base/Dockerfile's Chrome comment:
# amd64 gets real Google Chrome; arm64's "chrome" is Playwright's automation
# Chromium). Chrome itself comes from `base`; do NOT reinstall it here. ───────
RUN ARCH=$(dpkg --print-architecture) \
    && if [ "$ARCH" = "amd64" ]; then \
        update-alternatives --set x-www-browser /usr/bin/google-chrome-stable 2>/dev/null || true; \
    fi

# ── Chrome enterprise policy (skip first-run metrics/sign-in/default-browser
# nags). The baked file is authoritative; `zeish-chrome-policy` can re-assert
# it from the copy kept under /usr/local/share for parity with box-chrome. ───
RUN mkdir -p /etc/opt/chrome/policies/managed /usr/local/share/zeish/chrome-policies
COPY config/chrome-policies/managed.json /etc/opt/chrome/policies/managed/managed.json
COPY config/chrome-policies/managed.json /usr/local/share/zeish/chrome-policies/managed.json

# ── Configs and scripts ──────────────────────────────────────────────────────
COPY config/supervisord.conf /etc/supervisor/supervisord.conf
COPY config/conf.d/desktop.conf /etc/supervisor/conf.d/desktop.conf
COPY config/wallpaper/zeish.png /usr/share/zeish/wallpaper.png
COPY config/dock /usr/share/zeish/dock
# xfwm4 otherwise copies its defaults into a new profile one setting at a time,
# which holds back window frames for about two seconds on every first boot.
COPY config/xfconf /etc/xdg/xfce4/xfconf/xfce-perchannel-xml
COPY run.json /etc/run.json
COPY scripts/entrypoint.sh /entrypoint.sh
COPY scripts/websockify-fork.py /usr/local/bin/websockify-fork
COPY scripts/zeish-chrome /usr/local/bin/zeish-chrome
COPY scripts/zeish-chrome-policy /usr/local/bin/zeish-chrome-policy
RUN chmod +x /entrypoint.sh /usr/local/bin/websockify-fork \
        /usr/local/bin/zeish-chrome /usr/local/bin/zeish-chrome-policy \
    # Chrome and Playwright's Chromium keep their icon next to the binary.
    && ln -s "$(dirname "$(readlink -f "$(command -v google-chrome-stable)")")/product_logo_48.png" \
        /usr/share/zeish/dock/chrome.png \
    && test -s /usr/share/zeish/dock/chrome.png

# Canonical runtime paths. /workspace already exists from base; agent-data is
# the volume-backed agent root (window registry, Chrome profile, jobs). Owned
# by the desktop user so an unprivileged session and the root sandboxd both
# write it.
RUN mkdir -p /var/log/supervisor /workspace /var/lib/zeish/agent-data \
    && chown -R ${USER}:${USER} /workspace /var/lib/zeish/agent-data

# -- Canonical desktop defaults ----------------------------------------------
# entrypoint.sh sources this. `docker run` inherits the ENV above; initd
# forwards only its own allowlist (DISPLAY / XAUTHORITY / XDG_RUNTIME_DIR /
# SANDBOXD_*) and sets HOME=/ - so without this file the two start paths would
# run the desktop with a different HOME/USER and a `docker run` smoke test
# would stop being evidence about the microVM. `:=` keeps a genuine runtime
# override winning, except HOME=/ which is initd's placeholder and is treated
# as unset. Values must match the ENV above.
RUN mkdir -p /etc/zeish && printf '%s\n' \
        ': "${USER:=user}"' \
        'if [ -z "${HOME:-}" ] || [ "${HOME}" = "/" ]; then HOME=/home/user; fi' \
        ': "${DISPLAY:=:1}"' \
        ': "${VNC_SOCKET:=/run/zeish/vnc.sock}"' \
        ': "${PROXY_PORT:=6080}"' \
        ': "${VNC_RESOLUTION:=1280x800}"' \
        ': "${VNC_DEPTH:=24}"' \
        ': "${XDG_RUNTIME_DIR:=/run/user/1000}"' \
        ': "${XAUTHORITY:=/run/zeish/Xauthority}"' \
        > /etc/zeish/desktop.env

EXPOSE ${PROXY_PORT}

# Image-owned liveness: the X server must answer AND every supervised unit
# (dbus/xvfb/xfwm4/dock/x11vnc/websockify) must be RUNNING — a bare
# `test -S /run/supervisor.sock` reported "healthy" even when x11vnc or
# websockify had crash-looped into FATAL and the noVNC desktop was dead.
# Counting is what makes that stick: `grep -q RUNNING` passed as soon as ONE
# unit was up, so a single crash-looped x11vnc still read healthy.
# chrome-prepare is a one-shot that exits by design, so it isn't counted.
# sandboxd is injected and supervised by initd, so its liveness is reported
# by the guest supervisor rather than here.
HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=3 \
    CMD xdpyinfo -display "$DISPLAY" >/dev/null 2>&1 || exit 1; \
        s=$(supervisorctl -c /etc/supervisor/supervisord.conf status 2>/dev/null | grep -v '^chrome-prepare '); \
        [ -n "$s" ] || exit 1; \
        total=$(echo "$s" | grep -c .); \
        running=$(echo "$s" | grep -c ' RUNNING '); \
        [ "$running" -eq "$total" ] || exit 1; \
        exit 0

# Docker Desktop: entrypoint.sh directly.
# microVM: initd (PID 1) reads /etc/run.json → /entrypoint.sh.
ENTRYPOINT ["/entrypoint.sh"]
