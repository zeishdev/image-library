#!/usr/bin/python3
"""Run websockify with fork-based workers, closed to web pages in the sandbox.

NOT `/usr/bin/env python3`: the base image puts pyenv's python3 shim ahead of
/usr/bin on PATH, but python3-websockify is only installed into the system
interpreter's site-packages. Pin the shebang so this keeps working regardless
of PATH/pyenv state.

Ubuntu 26.04 ships Python 3.14, where multiprocessing defaults to forkserver
on POSIX. The distro websockify package expects fork-style socket inheritance;
with forkserver, accepted HTTP/WebSocket connections can hang while child
processes spin. Force fork before entering websockify's CLI.
"""

import ipaddress
import multiprocessing as mp
from urllib.parse import urlsplit

from websockify import auth_plugins, websocketproxy

# sandboxd's desktop gateway adds this to the WebSockets it lets through. No web
# page can set a header on one.
GATEWAY_HEADER = "X-Zeish-Gateway"


def is_loopback_name(host: str) -> bool:
    name = urlsplit(f"//{host}").hostname or ""
    if name == "localhost":
        return True
    try:
        return ipaddress.ip_address(name).is_loopback
    except ValueError:
        return False


def may_connect(headers, peer: str, own: str) -> bool:
    """Whether a WebSocket may see and control the desktop.

    Any page open in the sandbox can reach this port. A browser names the site of
    the page in Origin, which for the viewer is the site it connects to.
    """
    if headers.get(GATEWAY_HEADER):
        return True
    host = headers.get("Host", "")
    origin = headers.get("Origin")
    if origin is not None and origin.partition("://")[2].lower() != host.lower():
        return False
    # A page can point its own name at this machine, and then both agree.
    from_here = peer == own or ipaddress.ip_address(peer).is_loopback
    return not from_here or is_loopback_name(host)


class ProxyRequestHandler(websocketproxy.ProxyRequestHandler):
    def auth_connection(self):
        super().auth_connection()
        if not may_connect(
            self.headers, self.client_address[0], self.request.getsockname()[0]
        ):
            error = auth_plugins.AuthenticationError(response_msg="Forbidden")
            self.send_auth_error(error)
            raise error


def main() -> None:
    try:
        mp.set_start_method("fork")
    except RuntimeError:
        pass
    # websockify's CLI has no option for the handler, only this default.
    websocketproxy.WebSocketProxy.__init__.__defaults__ = (ProxyRequestHandler,)
    websocketproxy.websockify_init()


if __name__ == "__main__":
    main()
