# agent-tools

Claude Code (`claude`), Codex (`codex`), Antigravity (`agy`), Grok (`grok`) and
OpenCode (`opencode`) as one versioned, read-only bundle at
`/opt/zeish/agent-tools`.

`base`, `desktop-x11` and `workstation` contain only the empty mount point and
the `PATH` entry. These CLIs release every few days and the desktop image is
several gigabytes, so keeping them apart means a CLI release rebuilds this
bundle and nothing else, and a desktop release doesn't move anyone's CLI
version. DeepSeek's DSec describes the same split between base image and toolkit
layers ([arXiv 2609.22978](https://arxiv.org/abs/2609.22978), section 5.1).

## Update a CLI

```sh
make update                       # every tool to its newest release
make update TOOLS="claude codex"  # or only some
```

This rewrites `lock/<tool>.json`: version, download URL and checksum per
architecture. Commit it, then tag `agent-tools/v<version>` to publish. The build
refuses a download whose checksum differs from the lock. Grok publishes no
checksum, so its lock holds the hash of the file `make update` downloaded.

The wrappers in `bin/` turn off each CLI's background updater, because the
bundle is read-only. Someone who wants another version installs it in their
sandbox as usual: `~/.local/bin` comes first on `PATH`, and so does npm's global
directory in a login shell. Other shells don't load nvm, so they don't see
npm's directory.

## Ship it

**Mounted (nothing but the bundle changes).** `make bundle PLATFORM=linux/amd64`
writes `out/linux-amd64/agent-tools.squashfs` and prints its digest. Upload it to
regiond's `/v1/templates/bundles` with `?scope=platform` and name it in a
template publication:

```json
{"digest": "sha256:<digest>", "mount_path": "/opt/zeish/agent-tools"}
```

Compute checks the digest again on each worker and mounts the bundle read-only.
A sandbox restored from a snapshot keeps the bundle that snapshot was taken
with; new template versions get the new one. A sandbox created from a Cloud
snapshot loses the bundle until Compute's `CreateFromBase` carries it over, so
releases use the composed form for now.

**Composed (what releases publish).** One extra layer on an image built from
`base`. The [release workflow](../../.github/workflows/build.yml) does this for
`desktop-x11` and `workstation`, with the versions in `lock/` at the tagged
commit, and publishes nothing if a CLI doesn't start. So a CLI update reaches
those images with their next release. To do the same locally:

```sh
make compose BASE=<image without the tools> AS=<new tag>
```

`smoke.sh` is the check. A tool added to `lock/` has to be added there too, or
the check fails.
