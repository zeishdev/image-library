# T3 Code on the Zeish desktop, with a screen of its own for each agent. The
# agent CLIs come with the desktop image. See README.md.

# Only moves files, so it runs natively for every target.
FROM --platform=$BUILDPLATFORM ubuntu:26.04@sha256:a8417def3fc37c2d8cf513fe69ef871d415a45a27847779fae461c5047710edd AS t3
ARG TARGETARCH
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*
RUN set -eu; \
    case "$TARGETARCH" in \
      amd64) arch=x64; sha=f0e117ca1fd9319a6161db432f99db7f51ef26d59e1efdb5dd3001eab97f75b2 ;; \
      arm64) arch=arm64; sha=2ca70437fa3e5ab01db0c9f97a8d4a8e9cd5f774815522816536f1ba6ed09bb5 ;; \
      *) echo "unsupported architecture: $TARGETARCH" >&2; exit 1 ;; \
    esac; \
    fetch() { \
      curl -fsSL --retry 3 -o /tmp/archive "https://github.com/pingdotgg/$1"; \
      echo "$2  /tmp/archive" | sha256sum -c -; \
    }; \
    mkdir -p /opt/t3 /usr/share/doc/t3os; \
    fetch "t3code/releases/download/v0.1.18/t3-0.1.18-linux-$arch.tar.gz" "$sha"; \
    tar -xzf /tmp/archive -C /opt/t3 --strip-components=1; \
    fetch t3os/releases/download/v0.0.8/t3os.tar.gz \
      23b54e9360157f8713462e51f52bbd2d2f4029fc00197fd7b4194a470ff929e6; \
    tar -xzf /tmp/archive -C /usr/share/doc/t3os --strip-components=1 t3os/LICENSE t3os/VERSION; \
    chmod -R a+rX /opt/t3

FROM ghcr.io/zeishdev/desktop-x11@sha256:d37e14ebd21e255524db0f9b7d96811ccb5ffc74e069cad60cb69988c7971d8f

LABEL org.opencontainers.image.title="t3os for Zeish" \
      org.opencontainers.image.description="T3 Code with a desktop screen for each agent"

# Only login shells have nvm's Node.js on PATH. The agents start the screen
# tools without one.
RUN . "$NVM_DIR/nvm.sh" \
    && for tool in node npm npx; do ln -s "$(command -v "$tool")" "/usr/local/bin/$tool"; done

COPY package.json package-lock.json screen.mjs /opt/t3os/
RUN npm ci --prefix /opt/t3os --omit=dev --no-audit --no-fund && npm cache clean --force

# Both read these files for every user and project, beside the user's own.
COPY config/codex.toml /etc/codex/config.toml
COPY config/opencode.json /etc/opencode/opencode.json
# Claude Code has no such file that leaves the user's own servers on.
COPY config/claude-mcp.json /etc/zeish/claude-mcp.json
COPY --chmod=755 bin/claude /opt/zeish/agent-tools/bin/claude

COPY --from=t3 /opt/t3 /opt/t3
COPY --from=t3 /usr/share/doc/t3os /usr/share/doc/t3os
COPY --chmod=755 bin/t3 /usr/local/bin/t3
COPY t3.conf /etc/supervisor/conf.d/t3.conf
COPY --chmod=755 entrypoint.sh /usr/local/bin/t3os-entrypoint
COPY run.json /etc/run.json

# Zeish opens the desktop through sandboxd, so noVNC needs no public port.
RUN sed -i 's/0\.0\.0\.0:%(ENV_PROXY_PORT)s/127.0.0.1:%(ENV_PROXY_PORT)s/' /etc/supervisor/supervisord.conf \
    && grep -qF '127.0.0.1:%(ENV_PROXY_PORT)s' /etc/supervisor/supervisord.conf \
    && bash -lc 't3 --version && claude --version && codex --version && opencode --version'

WORKDIR /workspace
ENTRYPOINT ["/usr/local/bin/t3os-entrypoint"]
