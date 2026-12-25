# Agent CLIs as their own versioned, read-only bundle, mounted (or composed) at
# /opt/zeish/agent-tools. Desktop and workstation images carry only the mount
# point, so a CLI release never rebuilds them. See README.md.

# The image that the `composed` and `smoke` targets add the tools to.
ARG IMAGE=scratch

# ── One stage per tool: bumping one re-downloads only that one ───────────────
# These stages only move files, so they run natively for every target.
FROM --platform=$BUILDPLATFORM ubuntu:26.04 AS fetch
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates python3 \
    && rm -rf /var/lib/apt/lists/*
COPY scripts/fetch.py /fetch.py
ARG TARGETARCH

FROM fetch AS antigravity
COPY lock/antigravity.json /
RUN python3 /fetch.py /antigravity.json "$TARGETARCH" /out
FROM fetch AS claude
COPY lock/claude.json /
RUN python3 /fetch.py /claude.json "$TARGETARCH" /out
FROM fetch AS codex
COPY lock/codex.json /
RUN python3 /fetch.py /codex.json "$TARGETARCH" /out
FROM fetch AS grok
COPY lock/grok.json /
RUN python3 /fetch.py /grok.json "$TARGETARCH" /out
FROM fetch AS opencode
COPY lock/opencode.json /
RUN python3 /fetch.py /opencode.json "$TARGETARCH" /out

# ── The tree, relative to the mount point ────────────────────────────────────
FROM scratch AS tree
COPY --link --from=antigravity /out /
COPY --link --from=claude /out /
COPY --link --from=codex /out /
COPY --link --from=grok /out /
COPY --link --from=opencode /out /
COPY --link bin /bin
COPY --link lock /lock

# ── SquashFS for compute's template bundles ──────────────────────────────────
# Root-owned with fixed timestamps, so the same lock gives the same digest. lz4
# is about a quarter larger than zstd, but the CLIs start from it faster.
FROM --platform=$BUILDPLATFORM ubuntu:26.04 AS squashfs
RUN apt-get update && apt-get install -y --no-install-recommends squashfs-tools \
    && rm -rf /var/lib/apt/lists/*
COPY --from=tree / /tree
RUN mksquashfs /tree /agent-tools.squashfs -comp lz4 -Xhc -b 128K \
        -all-root -mkfs-time 0 -all-time 0 -no-xattrs -no-progress -quiet

FROM scratch AS bundle
COPY --from=squashfs /agent-tools.squashfs /

# ── One extra layer on an image built from base ──────────────────────────────
# --link makes the layer independent of the image below it, so a tools release
# uploads only itself. The release workflow publishes desktop-x11 and
# workstation this way.
FROM ${IMAGE} AS composed
COPY --link --from=tree / /opt/zeish/agent-tools/

# Fails unless every CLI starts in the composed image. Never published.
FROM composed AS smoke
COPY smoke.sh /tmp/smoke.sh
RUN bash /tmp/smoke.sh

# Last, so a plain build and the release workflow publish the OCI form.
FROM tree
