# docker

Ubuntu 26.04 with Docker CE, Buildx and the Docker Compose plugin, for
sandboxes that run containers themselves.

The entrypoint, `zeish-docker-init`, starts `dockerd` and then runs the
image command (default `sleep infinity`). Zeish's initd is PID 1 and runs no
init system, so the script:

1. mounts cgroup2 at `/sys/fs/cgroup` if it is not mounted;
2. prepares `/var/lib/docker` (see Storage);
3. checks that the guest kernel has iptables `nat`/`filter` tables;
4. starts `dockerd` under a restart loop and waits for it to answer;
5. execs the command.

If any step fails, it logs why to stderr (the machine log) and still runs the
command, so the sandbox stays reachable. `dockerd`'s own log is
`/var/log/dockerd.log`.

## Configuration

`/etc/docker/daemon.json`: `overlay2` storage (the containerd image store is
off, so all image data is under `/var/lib/docker`), and
capped `json-file` logs. iptables uses the legacy backend.

| Variable | Effect |
| --- | --- |
| `ZEISH_DOCKER_DISABLE=1` | Do not start `dockerd`. |
| `ZEISH_DOCKER_TMPFS_SIZE` | Size of the RAM-backed ext4 store, e.g. `8g` (default: half of guest RAM). |
| `ZEISH_DOCKER_READY_TIMEOUT` | Seconds to wait for the local daemon, from 1 to 999 (default 30). |
| `ZEISH_DOCKER_SCRATCH=1` | Require an ext4 volume at `/mnt/volumes/docker-scratch` and bind it to `/var/lib/docker`. Wait up to 60 seconds for initd to mount it. |

## Storage

The guest root is overlayfs on tmpfs, and overlay2 cannot use overlayfs as
its upper layer. If a disk is already mounted at `/var/lib/docker` (a volume
attached there), it is used as is. Otherwise an ext4 filesystem is mounted from a sparse file on tmpfs. This
provides the extended attributes Docker needs to unpack layers while keeping
image layers and container writes in guest RAM as part of memory snapshots. Size the sandbox's memory for the images it will pull.

For disk-backed Docker in an ordinary sandbox, attach a dedicated ext4
volume at `/mnt/volumes/docker-scratch` and set `ZEISH_DOCKER_SCRATCH=1` in
the workload environment. If the mount is missing, Docker stays stopped
and the workload still starts. Keep the volume attached for the lifetime
of the daemon. Compute currently rejects these machines as sources for
base publication.

## Internet access

When Zeish injects `ZEISH_EGRESS_PROXY`, the entrypoint enables IPv6 on
Docker bridges if the guest kernel supports IPv6 NAT and filtering. This
lets containers reach the guest's Zeish resolver and HTTP proxy. Docker
CLI proxy defaults are initialized from the workload environment when the
user has no default proxy configuration. Container policy is still
enforced by Zeish. Public access follows the sandbox's effective internet
policy, which defaults to allow-all.

## Kernel requirements

Bridge networking needs `BRIDGE`, `BRIDGE_NETFILTER`, `VETH`, conntrack, NAT,
and the iptables `filter`/`nat` tables in the guest kernel. Docker 28+ also
uses the `raw` table. If any enabled IP family lacks it, the entrypoint sets
`DOCKER_INSECURE_NO_IPTABLES_RAW=1`. The kernel build enables and checks
these guest options in `build.sh`.

## Test

```sh
make -C images/docker smoke     # privileged container on a dev machine
./smoke.sh IMAGE --scratch      # same smoke plus a delayed ext4 loop mount
./smoke.sh --in-guest           # inside a sandbox (copy this directory in)
```

The smoke test checks `docker run hello-world` and a two-service compose
stack on a user-defined network.

To size a sandbox for a live test, `./footprint.sh IMAGE [MIB...]` runs the
bridge egress, layer unpacking and running-container workloads under a
memory cap with no swap. It reports the container's memory counters, which
exclude the guest kernel and Zeish's own guest processes, so treat the
smallest passing cap as a floor and not as a sandbox size.
