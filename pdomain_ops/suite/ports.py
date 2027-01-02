"""Port selection and held-socket binding for SPA bootstrap."""

from __future__ import annotations

import logging
import socket
import sys

logger = logging.getLogger(__name__)

MIN_PORT = 1
MAX_PORT = 65535
_LISTEN_BACKLOG = 2048


def is_valid_port(port: int) -> bool:
    """Return True when *port* is a usable TCP port number (1-65535)."""
    return MIN_PORT <= port <= MAX_PORT


def normalize_host(host: str) -> str:
    """Strip brackets from an IPv6 literal such as ``[::1]``."""
    if host.startswith("[") and host.endswith("]"):
        return host[1:-1]
    return host


def url_host(host: str) -> str:
    """Return *host* formatted for a URL, bracketing IPv6 literals."""
    bare = normalize_host(host)
    return f"[{bare}]" if ":" in bare else bare


def _bind_one(host: str, port: int) -> socket.socket:
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    sock = socket.socket(family, socket.SOCK_STREAM)
    try:
        if sys.platform == "win32":
            exclusive = getattr(socket, "SO_EXCLUSIVEADDRUSE", None)
            if isinstance(exclusive, int):
                sock.setsockopt(socket.SOL_SOCKET, exclusive, 1)
        elif sys.platform.startswith("linux"):
            # Matches uvicorn: allows quick restart past TIME_WAIT while still
            # refusing any port with a live listener (wildcard included).
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((host, port))
        # Listen immediately: a bound-but-not-listening socket can be shared by
        # another SO_REUSEADDR socket on Linux.
        sock.listen(_LISTEN_BACKLOG)
        sock.set_inheritable(True)
    except BaseException:
        sock.close()
        raise
    return sock


def bind_listening_socket(
    preferred: int,
    host: str = "127.0.0.1",
    max_attempts: int = 100,
) -> socket.socket:
    """Bind and listen on the first free port in ``[preferred, preferred + max_attempts)``.

    The caller owns the returned socket and passes it to uvicorn (avoiding the
    probe-then-bind race). ``preferred == 0`` asks the kernel for any free port.
    Logs a warning when the bound port differs from *preferred*.
    """
    bare = normalize_host(host)
    last = 0 if preferred == 0 else min(preferred + max_attempts - 1, MAX_PORT)
    for port in range(preferred, last + 1):
        try:
            sock = _bind_one(bare, port)
        except OSError:
            continue
        actual = int(sock.getsockname()[1])
        if preferred not in {0, actual}:
            logger.warning(
                "Requested port %d on %s is in use; using port %d instead.",
                preferred,
                host,
                actual,
            )
        return sock

    raise RuntimeError(f"Could not find a free port in range [{preferred}, {last}] on {host!r}.")


def find_available_port(
    preferred: int,
    host: str = "127.0.0.1",
    max_attempts: int = 100,
) -> int:
    """Return *preferred* if bindable, else the next free port in the window.

    Closes the probe socket before returning; prefer :func:`bind_listening_socket`
    when the caller can hand a held socket directly to uvicorn.
    """
    with bind_listening_socket(preferred=preferred, host=host, max_attempts=max_attempts) as sock:
        return int(sock.getsockname()[1])
