#!/bin/bash
# Smoke test for the docker template, run either
#   - on a dev machine: ./smoke.sh IMAGE   (privileged container), or
#   - on a dev machine with loop support: ./smoke.sh IMAGE --scratch
#   - inside a Zeish sandbox: ./smoke.sh --in-guest
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"

checks() (
  info=$(docker info -f 'driver={{.Driver}} cgroup={{.CgroupVersion}} root={{.DockerRootDir}}')
  echo "$info"
  [[ "$info" == 'driver=overlay2 cgroup=2 root=/var/lib/docker' ]]
  if [[ "${ZEISH_DOCKER_SCRATCH:-0}" == 1 ]]; then
    [[ "$(findmnt -n -o FSTYPE --mountpoint /var/lib/docker)" == ext4 ]]
    [[ /mnt/volumes/docker-scratch -ef /var/lib/docker ]]
    echo "ok: Docker data root is on the ext4 scratch volume"
  fi
  [[ "$(findmnt -n -o FSTYPE --mountpoint /var/lib/docker)" == ext4 ]]
  docker run --rm --network none curlimages/curl:8.11.1 --version >/dev/null
  echo "ok: image layers unpack on the Docker data root"
  if [[ -n "${ZEISH_EGRESS_PROXY:-}" ]]; then
    docker network inspect bridge -f '{{.EnableIPv6}}' | grep -qx true
    docker run --rm busybox:1.37 nslookup -type=a example.com
    docker run --rm curlimages/curl:8.11.1 -fsS --max-time 15 https://example.com >/dev/null
    net="zeish-egress-smoke-$$"
    docker network create "$net" >/dev/null
    trap 'docker network rm "$net" >/dev/null' EXIT
    docker network inspect "$net" -f '{{.EnableIPv6}}' | grep -qx true
    docker run --rm --network "$net" busybox:1.37 nslookup -type=a example.com
    docker run --rm --network "$net" curlimages/curl:8.11.1 -fsS --max-time 15 https://example.com >/dev/null
    docker network rm "$net" >/dev/null
    trap - EXIT
    echo "ok: default and user-defined bridge DNS and HTTPS"
  fi
  docker run --rm hello-world | grep 'Hello from Docker!' >/dev/null
  echo "ok: hello-world"
  compose=(docker compose -f "$1" -p "zeish-smoke-$$")
  trap '"${compose[@]}" down -v' EXIT
  "${compose[@]}" up --abort-on-container-exit --exit-code-from client
  echo "ok: compose two services + network"
)

if [[ "${1:-}" == "--in-guest" ]]; then
  checks "$here/testdata/compose.yaml"
  exit 0
fi

image="${1:?usage: smoke.sh IMAGE [--scratch] | --in-guest}"
if [[ "${2:-}" == --scratch ]]; then
  docker run --rm --privileged -e ZEISH_DOCKER_SCRATCH=1 \
    -v "$here:/smoke:ro" --entrypoint bash "$image" -ec '
      scratch=/mnt/volumes/docker-scratch
      mkdir -p "$scratch"
      truncate -s 512M /tmp/docker-scratch.ext4
      mkfs.ext4 -q /tmp/docker-scratch.ext4
      # Exercise the same late attachment the guest can see on a cold boot.
      (sleep 2; mount -o loop,nosuid,nodev /tmp/docker-scratch.ext4 "$scratch") &
      exec /usr/local/bin/zeish-docker-init /smoke/smoke.sh --in-guest
    '
  exit 0
fi
name="zeish-docker-smoke-$$"
docker run -d --rm --privileged --name "$name" -v "$here:/smoke:ro" "$image" >/dev/null
trap 'docker rm -f "$name" >/dev/null 2>&1 || true' EXIT
for _ in $(seq 100); do
  docker exec "$name" docker info >/dev/null 2>&1 && break
  sleep 0.3
done
docker exec "$name" /smoke/smoke.sh --in-guest
