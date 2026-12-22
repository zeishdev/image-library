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
with; new template versions get the new one. Zeish Cloud doesn't name bundles in
its publications yet, so today this path needs a direct call to regiond.

**Composed (works with any registry).** One extra layer on a published image:

```sh
make compose BASE=ghcr.io/zeishdev/desktop-x11:<tag> TAG=<tools tag> AS=<new tag>
make smoke BASE=<new tag>
```
