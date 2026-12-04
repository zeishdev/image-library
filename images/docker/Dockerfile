FROM ubuntu:26.04

ARG DEBIAN_FRONTEND=noninteractive

# ── Docker CE from Docker's apt repository ────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates curl gnupg iproute2 iptables procps util-linux e2fsprogs jq git \
    && install -m 0755 -d /etc/apt/keyrings \
    && curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc \
    && chmod a+r /etc/apt/keyrings/docker.asc \
    && . /etc/os-release \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu ${VERSION_CODENAME} stable" \
        > /etc/apt/sources.list.d/docker.list \
    && apt-get update && apt-get install -y --no-install-recommends \
        docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# iptables-legacy works on every Zeish guest kernel that has iptables; the
# nft backend needs CONFIG_NF_TABLES, which older guest kernels lack.
RUN update-alternatives --set iptables /usr/sbin/iptables-legacy \
    && update-alternatives --set ip6tables /usr/sbin/ip6tables-legacy

COPY rootfs/ /

# No USER: dockerd needs root, and a baked Config.User breaks initd's
# workload exec (see base/Dockerfile).
WORKDIR /workspace
ENTRYPOINT ["/usr/local/bin/zeish-docker-init"]
CMD ["sleep", "infinity"]
