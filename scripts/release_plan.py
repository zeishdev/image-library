#!/usr/bin/env python3
"""Decide what a release tag publishes, as GitHub Actions outputs.

usage: release_plan.py <image>/v<version> <registry/owner>

An image built from `base` has no agent CLIs of its own, only the mount point
for them, so its release has to add images/agent-tools. This reads that from the
Dockerfile instead of a list, so a new image can't be forgotten.
"""

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TAG = re.compile(r"(?P<image>[a-z0-9][a-z0-9-]*)/(?P<version>v\d+\.\d+\.\d+(?P<suffix>-[0-9A-Za-z.-]+)?)")
FROM_BASE = re.compile(r"^FROM\s+(?:--\S+\s+)*ghcr\.io/[^/\s]+/base(?=[:@\s]|$)", re.MULTILINE | re.IGNORECASE)
# Native runner per platform, no QEMU emulation. arm64 in particular was taking
# 45-60+ minutes emulated (syscall-heavy steps like apt-installing Chromium's
# dependency set); native arm64 runners build at the same speed as amd64.
RUNNERS = {"linux/amd64": "ubuntu-latest", "linux/arm64": "ubuntu-24.04-arm"}


def plan(tag, registry, root=ROOT):
    match = TAG.fullmatch(tag)
    if not match:
        raise SystemExit(f"{tag}: a release tag looks like <image>/v1.2.3 or <image>/v1.2.3-rc.1")
    image = match["image"]
    directory = root / "images" / image
    if not (directory / "Dockerfile").is_file():
        raise SystemExit(f"{tag}: there is no images/{image}/Dockerfile")

    listed = directory / "platform"
    platforms = "".join(listed.read_text().split()).split(",") if listed.is_file() else ["linux/amd64"]
    name = f"{registry}/{image}"
    tags = [f"{name}:{match['version']}"]
    if not match["suffix"]:
        tags.append(f"{name}:latest")
    return {
        "image": image,
        "platform_matrix": [{"platform": p, "runner": RUNNERS[p]} for p in platforms if p],
        "agent_tools": bool(FROM_BASE.search((directory / "Dockerfile").read_text())),
        "tags": " ".join(tags),
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    for key, value in plan(sys.argv[1], sys.argv[2]).items():
        print(f"{key}={value if isinstance(value, str) else json.dumps(value)}")
