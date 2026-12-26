FROM ubuntu:26.04

ARG DEBIAN_FRONTEND=noninteractive

# Zeish Cloud writes the settings and starts both servers when a volume is
# shared, so the packages must not start them or leave a password database.
RUN printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d \
    && chmod +x /usr/sbin/policy-rc.d \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates iproute2 nfs-ganesha nfs-ganesha-vfs procps samba \
    && rm /usr/sbin/policy-rc.d \
    && rm -f /var/lib/samba/private/*.tdb \
    && apt-get clean && rm -rf /var/lib/apt/lists/* \
    && command -v smbd smbpasswd ganesha.nfsd pgrep

# No USER: both servers need root (see base/Dockerfile).
CMD ["sleep", "infinity"]
