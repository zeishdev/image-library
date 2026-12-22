#!/usr/bin/env python3
"""Download one locked tool into <out>/<tool>, refusing any checksum mismatch.

usage: fetch.py <lock/tool.json> <arch> <out>
"""

import hashlib
import json
import pathlib
import sys
import tarfile
import tempfile
import urllib.request

# Archives that hold a single binary under the vendor's own name.
BINARY = {"antigravity": "agy"}


def main():
    lock, arch, out = sys.argv[1:]
    tool = pathlib.Path(lock).stem
    artifact = json.loads(pathlib.Path(lock).read_text())["artifacts"][arch]
    algorithm = "sha512" if "sha512" in artifact else "sha256"
    destination = pathlib.Path(out) / tool
    destination.mkdir(parents=True)

    digest = hashlib.new(algorithm)
    request = urllib.request.Request(artifact["url"], headers={"User-Agent": "curl/8"})
    with tempfile.TemporaryFile() as download:
        with urllib.request.urlopen(request, timeout=60) as response:
            while chunk := response.read(1 << 20):
                digest.update(chunk)
                download.write(chunk)
        if digest.hexdigest() != artifact[algorithm]:
            raise SystemExit(f"{tool}: {algorithm} is {digest.hexdigest()}, lock says {artifact[algorithm]}")
        download.seek(0)
        if artifact["url"].endswith(".tar.gz"):
            with tarfile.open(fileobj=download, mode="r:gz") as archive:
                archive.extractall(destination, filter="data")
            if tool in BINARY:
                (destination / tool).rename(destination / BINARY[tool])
        else:
            binary = destination / tool
            with binary.open("wb") as target:
                while chunk := download.read(1 << 20):
                    target.write(chunk)
            binary.chmod(0o755)


if __name__ == "__main__":
    main()
