"""Who may open the desktop's WebSocket. Needs no websockify."""

import importlib.util
import sys
import types
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "images/desktop-x11/scripts/websockify-fork.py"


def load():
    package = types.ModuleType("websockify")
    package.auth_plugins = types.ModuleType("auth_plugins")
    package.websocketproxy = types.ModuleType("websocketproxy")
    package.websocketproxy.ProxyRequestHandler = object
    sys.modules["websockify"] = package
    spec = importlib.util.spec_from_file_location("websockify_fork", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


may_connect = load().may_connect
LOCAL = ("127.0.0.1", "127.0.0.1")
GUEST = ("10.0.0.2", "10.0.0.2")
OUTSIDE = ("10.0.0.1", "10.0.0.2")


class DesktopWebSocketTest(unittest.TestCase):
    def check(self, allowed, where, host, origin=None, **headers):
        headers = {"Host": host, **headers}
        if origin is not None:
            headers["Origin"] = origin
        self.assertIs(may_connect(headers, *where), allowed, (where, headers))

    def test_pages_of_other_sites_are_refused(self):
        for origin in ("https://evil.example", "http://127.0.0.1:7777", "null"):
            self.check(False, LOCAL, "127.0.0.1:6080", origin)
            self.check(False, GUEST, "10.0.0.2:6080", origin)
            self.check(False, OUTSIDE, "box.example.test", origin)

    def test_a_name_that_points_here_is_refused(self):
        self.check(False, LOCAL, "evil.example:6080", "http://evil.example:6080")
        self.check(False, GUEST, "evil.example:6080", "http://evil.example:6080")

    def test_viewers_are_let_in(self):
        self.check(True, OUTSIDE, "Box.example.test", "https://box.example.test")
        self.check(True, LOCAL, "localhost:6080", "http://localhost:6080")
        self.check(True, LOCAL, "[::1]:6080", "http://[::1]:6080")
        self.check(True, OUTSIDE, "box.example.test")
        gateway = {"X-Zeish-Gateway": "1"}
        self.check(True, LOCAL, "box.test", "https://box.test", **gateway)

    def test_raw_vnc_has_no_port(self):
        # x11vnc answers WebSockets itself and does not look at Origin.
        config = (SCRIPT.parents[1] / "config/supervisord.conf").read_text()
        command = next(l for l in config.splitlines() if "exec x11vnc" in l)
        self.assertIn("-rfbport 0 -rfbportv6 0 -unixsock ", command)


if __name__ == "__main__":
    unittest.main()
