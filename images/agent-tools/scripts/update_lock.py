#!/usr/bin/env python3
"""Refresh lock/<tool>.json to the newest official release of each agent CLI.

usage: update_lock.py [tool ...]      (no names = every tool)

Reads only the vendors' own release endpoints. Checksums come from the vendor
where one is published. Grok publishes none, so its artifact is downloaded over
HTTPS and hashed here; later builds are then held to that hash.
"""

import hashlib
import json
import pathlib
import sys
import urllib.request

LOCK = pathlib.Path(__file__).resolve().parent.parent / "lock"
ARCHES = ("amd64", "arm64")


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "curl/8"})
    return urllib.request.urlopen(request, timeout=60)


def text(url):
    with fetch(url) as response:
        return response.read().decode().strip()


def github(repo, names):
    release = json.loads(text(f"https://api.github.com/repos/{repo}/releases/latest"))
    assets = {asset["name"]: asset for asset in release["assets"]}
    artifacts = {}
    for arch, name in names.items():
        algorithm, digest = assets[name]["digest"].split(":")
        artifacts[arch] = {"url": assets[name]["browser_download_url"], algorithm: digest}
    return release["tag_name"], artifacts


def claude():
    base = "https://downloads.claude.ai/claude-code-releases"
    version = text(f"{base}/latest")
    platforms = json.loads(text(f"{base}/{version}/manifest.json"))["platforms"]
    return version, {
        arch: {
            "url": f"{base}/{version}/linux-{name}/claude",
            "sha256": platforms[f"linux-{name}"]["checksum"],
        }
        for arch, name in (("amd64", "x64"), ("arm64", "arm64"))
    }


def codex():
    tag, artifacts = github("openai/codex", {
        "amd64": "codex-package-x86_64-unknown-linux-musl.tar.gz",
        "arm64": "codex-package-aarch64-unknown-linux-musl.tar.gz",
    })
    return tag[len("rust-v"):], artifacts


def opencode():
    # "baseline" runs on x86-64 CPUs without AVX2, which some hosts hide.
    tag, artifacts = github("anomalyco/opencode", {
        "amd64": "opencode-linux-x64-baseline.tar.gz",
        "arm64": "opencode-linux-arm64.tar.gz",
    })
    return tag[len("v"):], artifacts


def antigravity():
    base = "https://antigravity-cli-auto-updater-974169037036.us-central1.run.app/manifests"
    manifests = {arch: json.loads(text(f"{base}/linux_{arch}.json")) for arch in ARCHES}
    versions = {manifest["version"] for manifest in manifests.values()}
    if len(versions) != 1:
        raise SystemExit(f"antigravity: architectures are on different versions: {versions}")
    return versions.pop(), {
        arch: {"url": manifest["url"], "sha512": manifest["sha512"]}
        for arch, manifest in manifests.items()
    }


def grok():
    version = text("https://x.ai/cli/stable")
    artifacts = {}
    for arch, name in (("amd64", "x86_64"), ("arm64", "aarch64")):
        url = f"https://x.ai/cli/grok-{version}-linux-{name}"
        digest = hashlib.sha256()
        with fetch(url) as response:
            for chunk in iter(lambda: response.read(1 << 20), b""):
                digest.update(chunk)
        artifacts[arch] = {"url": url, "sha256": digest.hexdigest()}
    return version, artifacts


TOOLS = {f.__name__: f for f in (antigravity, claude, codex, grok, opencode)}


def main():
    names = sys.argv[1:] or list(TOOLS)
    unknown = set(names) - set(TOOLS)
    if unknown:
        raise SystemExit(f"unknown tool: {', '.join(sorted(unknown))}")
    LOCK.mkdir(exist_ok=True)
    for name in names:
        path = LOCK / f"{name}.json"
        before = json.loads(path.read_text())["version"] if path.exists() else "none"
        version, artifacts = TOOLS[name]()
        path.write_text(json.dumps({"version": version, "artifacts": artifacts}, indent=2) + "\n")
        print(f"{name}: {before} -> {version}")


if __name__ == "__main__":
    main()
