#!/bin/bash
# Measure the memory the docker template needs for each qualification workload,
# to size a small live test sandbox. Runs the image privileged under a memory
# cap with no swap and reports the cgroup's peak and end-of-run counters.
#
#   ./footprint.sh IMAGE [MEMORY_MIB...]      (default: 320 256 224 192)
#
# The cgroup covers the Docker processes, the RAM-backed ext4 store and the
# page cache they touch. It does not cover a guest kernel, initd or sandboxd.
# Needs cgroup v2 and network access to Docker Hub.
# DROP_CACHES=1 empties the Docker host's page cache before each run, so that
# binaries read from the image are charged to the measured cgroup.
set -euo pipefail

image="${1:?usage: footprint.sh IMAGE [MEMORY_MIB...]}"
shift
sizes=("$@")
[[ ${#sizes[@]} -gt 0 ]] || sizes=(320 256 224 192)

curl_image=curlimages/curl:8.11.1
here="$(cd "$(dirname "$0")" && pwd)"

# Each workload runs under zeish-docker-init, after dockerd is ready.
workload() {
  echo 'set -euo pipefail; docker info >/dev/null'
  case "$1" in
    default-net) cat <<EOF
for net in bridge custom; do
  [[ \$net == bridge ]] || docker network create \$net >/dev/null
  docker run --rm --network \$net busybox:1.37 nslookup -type=a example.com >/dev/null
  docker run --rm --network \$net $curl_image -fsS --max-time 30 https://example.com >/dev/null
done
EOF
      ;;
    storage) cat <<EOF
[[ \$(findmnt -n -o FSTYPE --mountpoint /var/lib/docker) == ext4 ]]
docker run --rm --network none $curl_image --version >/dev/null
docker image rm $curl_image >/dev/null
docker run --rm hello-world >/dev/null
docker image rm hello-world >/dev/null
docker compose -f /qualification/compose.yaml -p footprint up --abort-on-container-exit --exit-code-from client >/dev/null 2>&1
docker compose -f /qualification/compose.yaml -p footprint down -v >/dev/null 2>&1
EOF
      ;;
    fork) cat <<EOF
docker run -d --name fork-live busybox:1.37 sleep 3600 >/dev/null
for i in 1 2 3; do
  docker exec fork-live true
  docker run --rm busybox:1.37 nslookup -type=a example.com >/dev/null
  docker run --rm $curl_image -fsS --max-time 30 https://example.com >/dev/null
done
EOF
      ;;
  esac
  cat <<'EOF'
kib() { echo $(($1 / 1024)); }
stat() { kib "$(awk -v k="$1" '$1 == k {print $2}' /sys/fs/cgroup/memory.stat)"; }
echo "RESULT peak_kib=$(kib "$(cat /sys/fs/cgroup/memory.peak)") anon_kib=$(stat anon) shmem_kib=$(stat shmem) file_kib=$(stat file) store_kib=$(df --output=used /var/lib/docker | tail -1 | tr -d ' ')"
EOF
}

printf '%-12s %6s %s\n' phase mib result
failed=0
for phase in default-net storage fork; do
  for mib in "${sizes[@]}"; do
    if [[ "${DROP_CACHES:-0}" == 1 ]]; then
      docker run --rm --privileged --entrypoint sh "$image" -c 'sync; echo 3 >/proc/sys/vm/drop_caches'
    fi
    # The tmpfs store defaults to half of the machine's RAM, not of the cap,
    # so set what a guest of this size would get.
    out=$(timeout 300 docker run --rm --privileged --cgroupns private \
      --memory "${mib}m" --memory-swap "${mib}m" \
      -e "ZEISH_DOCKER_TMPFS_SIZE=$((mib / 2))m" \
      -v "$here/testdata:/qualification:ro" \
      "$image" bash -c "$(workload "$phase")" 2>&1) && rc=0 || rc=$?
    result=$(sed -n 's/^RESULT //p' <<<"$out")
    if [[ $rc != 0 || -z "$result" ]]; then
      result="FAIL rc=$rc: $(grep -v "^$" <<<"$out" | tail -3 | tr "\n" " ")"
      failed=1
    fi
    printf '%-12s %6s %s\n' "$phase" "$mib" "$result"
  done
done
exit "$failed"
