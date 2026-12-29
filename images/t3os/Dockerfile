FROM node:24-bookworm-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202 AS node

# Download and extract on the builder's native architecture.
FROM --platform=$BUILDPLATFORM ubuntu:26.04@sha256:a8417def3fc37c2d8cf513fe69ef871d415a45a27847779fae461c5047710edd AS t3-release
ARG TARGETARCH
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*

RUN set -eu; \
    case "$TARGETARCH" in \
      amd64) t3_arch=x64; t3_sha=f0e117ca1fd9319a6161db432f99db7f51ef26d59e1efdb5dd3001eab97f75b2 ;; \
      arm64) t3_arch=arm64; t3_sha=2ca70437fa3e5ab01db0c9f97a8d4a8e9cd5f774815522816536f1ba6ed09bb5 ;; \
      *) printf 'Unsupported architecture: %s\n' "$TARGETARCH" >&2; exit 1 ;; \
    esac; \
    download_dir="$(mktemp -d)"; \
    curl -fsSL --retry 3 -o "$download_dir/t3.tar.gz" \
      "https://github.com/pingdotgg/t3code/releases/download/v0.1.18/t3-0.1.18-linux-${t3_arch}.tar.gz"; \
    printf '%s  %s\n' "$t3_sha" "$download_dir/t3.tar.gz" | sha256sum -c -; \
    mkdir -p /opt/t3; \
    tar -xzf "$download_dir/t3.tar.gz" -C /opt/t3 --strip-components=1; \
    curl -fsSL --retry 3 -o "$download_dir/t3os.tar.gz" \
      https://github.com/pingdotgg/t3os/releases/download/v0.0.8/t3os.tar.gz; \
    printf '%s  %s\n' 23b54e9360157f8713462e51f52bbd2d2f4029fc00197fd7b4194a470ff929e6 \
      "$download_dir/t3os.tar.gz" | sha256sum -c -; \
    mkdir -p /usr/share/doc/t3os; \
    tar -xzf "$download_dir/t3os.tar.gz" -C /usr/share/doc/t3os --strip-components=1 \
      t3os/LICENSE t3os/VERSION; \
    rm -rf "$download_dir"; \
    chmod -R a+rX /opt/t3

FROM ghcr.io/zeishdev/desktop-x11@sha256:d37e14ebd21e255524db0f9b7d96811ccb5ffc74e069cad60cb69988c7971d8f
ARG DEBIAN_FRONTEND=noninteractive

LABEL org.opencontainers.image.title="t3os for Zeish" \
      org.opencontainers.image.description="T3 Code, Codex, and Claude Code with per-agent desktops" \
      org.opencontainers.image.source="https://github.com/zeishdev/image-library" \
      org.opencontainers.image.version="0.1.0"

RUN apt-get update \
    && apt-get install -y --no-install-recommends socat \
    && rm -rf /var/lib/apt/lists/*

COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/npm
RUN ln -sf ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -sf ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
    && /usr/local/bin/npm install --prefix /opt/t3os --no-audit --no-fund \
        @anthropic-ai/claude-code@2.1.358 @openai/codex@0.180.0 \
        @zeish/sdk@0.4.0 @modelcontextprotocol/sdk@1.32.3 zod@4.4.3 \
    && /usr/local/bin/npm cache clean --force

COPY --from=t3-release /opt/t3 /opt/t3
COPY --from=t3-release /usr/share/doc/t3os /usr/share/doc/t3os
COPY --chmod=755 t3 claude codex t3os-vnc /usr/local/bin/
COPY desktop.mjs /opt/t3os/desktop.mjs
COPY claude-mcp.json /etc/zeish/t3os-mcp.json
COPY t3os.conf /etc/supervisor/conf.d/t3os.conf
COPY --chmod=755 entrypoint.sh /usr/local/bin/t3os-entrypoint
COPY run.json /etc/run.json

# The desktop gateway, served by sandboxd, is the only browser viewer route.
# The native VNC helper only reads the root-owned Xvfb VNC sockets over SSH.
RUN sed -i 's/0\.0\.0\.0:%(ENV_PROXY_PORT)s/127.0.0.1:%(ENV_PROXY_PORT)s/' /etc/supervisor/supervisord.conf \
    && grep -F '127.0.0.1:%(ENV_PROXY_PORT)s' /etc/supervisor/supervisord.conf \
    && t3 --version && codex --version && claude --version

WORKDIR /workspace
ENTRYPOINT ["/usr/local/bin/t3os-entrypoint"]
