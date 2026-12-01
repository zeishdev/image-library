#!/bin/bash
# Smoke test for the docker template, run either
#   - on a dev machine: ./smoke.sh IMAGE   (privileged container), or
#   - inside a Zeish sandbox: ./smoke.sh --in-guest
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"

checks() {
  docker info -f 'driver={{.Driver}} cgroup={{.CgroupVersion}} root={{.DockerRootDir}}'
  docker run --rm hello-world | grep -q 'Hello from Docker!'
  echo "ok: hello-world"
  docker compose -f "$1" -p zeish-smoke up --abort-on-container-exit --exit-code-from client
  docker compose -f "$1" -p zeish-smoke down -v
  echo "ok: compose two services + network"
}

if [[ "${1:-}" == "--in-guest" ]]; then
  checks "$here/testdata/compose.yaml"
  exit 0
fi

image="${1:?usage: smoke.sh IMAGE | --in-guest}"
name="zeish-docker-smoke-$$"
docker run -d --rm --privileged --name "$name" -v "$here:/smoke:ro" "$image" >/dev/null
trap 'docker rm -f "$name" >/dev/null 2>&1 || true' EXIT
for _ in $(seq 100); do
  docker exec "$name" docker info >/dev/null 2>&1 && break
  sleep 0.3
done
docker exec "$name" /smoke/smoke.sh --in-guest
