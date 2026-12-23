"""What a release tag publishes. The release workflow runs these before it builds."""

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from release_plan import plan  # noqa: E402

REGISTRY = "ghcr.io/zeishdev"


class ReleasePlanTest(unittest.TestCase):
    def test_images_without_their_own_clis_get_the_agent_tools(self):
        for image in ("desktop-x11", "workstation"):
            self.assertTrue(plan(f"{image}/v1.2.3", REGISTRY)["agent_tools"], image)

    def test_other_images_are_published_as_built(self):
        for image in ("agent-tools", "base", "docker", "ubuntu"):
            self.assertFalse(plan(f"{image}/v1.2.3", REGISTRY)["agent_tools"], image)

    def test_an_image_from_base_is_recognised_however_it_names_it(self):
        lines = {
            "FROM ghcr.io/zeishdev/base": True,
            "FROM ghcr.io/zeishdev/base@sha256:abc AS desktop": True,
            "FROM alpine AS tools\nFROM --platform=linux/amd64 ghcr.io/zeishdev/base:v1.3.0": True,
            "FROM ghcr.io/zeishdev/base-slim:latest": False,
            "# FROM ghcr.io/zeishdev/base:latest\nFROM ubuntu:26.04": False,
        }
        for dockerfile, expected in lines.items():
            with self.subTest(dockerfile), tempfile.TemporaryDirectory() as root:
                image = pathlib.Path(root) / "images" / "new"
                image.mkdir(parents=True)
                (image / "Dockerfile").write_text(dockerfile + "\n")
                self.assertEqual(plan("new/v1.0.0", REGISTRY, pathlib.Path(root))["agent_tools"], expected)

    def test_only_a_normal_version_moves_latest(self):
        name = f"{REGISTRY}/desktop-x11"
        self.assertEqual(plan("desktop-x11/v1.1.0", REGISTRY)["tags"], f"{name}:v1.1.0 {name}:latest")
        for version in ("v1.1.0-rc.1", "v1.1.0-test", "v1.1.0-0"):
            self.assertEqual(plan(f"desktop-x11/{version}", REGISTRY)["tags"], f"{name}:{version}")

    def test_refuses_what_is_not_a_release(self):
        for tag in ("desktop-x11/v1", "desktop-x11/vnext", "desktop-x11/v1.1.0 x", "v1.1.0", "nope/v1.0.0", "../x/v1.0.0"):
            with self.subTest(tag), self.assertRaises(SystemExit):
                plan(tag, REGISTRY)

    def test_builds_each_listed_platform_on_its_own_runner(self):
        self.assertEqual(
            plan("workstation/v1.4.0", REGISTRY)["platform_matrix"],
            [
                {"platform": "linux/amd64", "runner": "ubuntu-latest"},
                {"platform": "linux/arm64", "runner": "ubuntu-24.04-arm"},
            ],
        )

    def test_prints_github_outputs(self):
        command = [sys.executable, ROOT / "scripts" / "release_plan.py", "workstation/v1.4.0-rc.1", REGISTRY]
        lines = subprocess.run(command, check=True, capture_output=True, text=True).stdout.splitlines()
        outputs = dict(line.split("=", 1) for line in lines)
        self.assertEqual(outputs["image"], "workstation")
        self.assertEqual(outputs["agent_tools"], "true")
        self.assertEqual(outputs["tags"], f"{REGISTRY}/workstation:v1.4.0-rc.1")
        self.assertEqual(len(json.loads(outputs["platform_matrix"])), 2)


if __name__ == "__main__":
    unittest.main()
