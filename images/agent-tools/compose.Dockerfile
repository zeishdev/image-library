# Puts the agent tools on top of any image built from base, as one extra layer.
# --link makes that layer independent of the image below it, so a tools release
# uploads only itself. Use it until a template mounts the bundle instead.
ARG IMAGE
ARG TOOLS
FROM ${TOOLS} AS tools
FROM ${IMAGE}
COPY --link --from=tools / /opt/zeish/agent-tools/
