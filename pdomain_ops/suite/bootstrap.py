"""SPA startup helpers: port resolution, held-socket binding, registry, URL output."""

from __future__ import annotations

import logging
import os
from typing import TYPE_CHECKING, NamedTuple

from pdomain_ops.suite.ports import (
    bind_listening_socket,
    find_available_port,
    is_valid_port,
    url_host,
)
from pdomain_ops.suite.register_self import register_self

if TYPE_CHECKING:
    import socket
    from collections.abc import Mapping

logger = logging.getLogger(__name__)


class BoundSpa(NamedTuple):
    """Port and open listening socket returned by :func:`bootstrap_spa_socket`."""

    port: int
    sock: socket.socket


def resolve_start_port(
    *,
    preferred: int,
    explicit_port: int | None = None,
    port_env: str | None = None,
    env: Mapping[str, str] | None = None,
) -> int:
    """Resolve the first port to try: *explicit_port*, then *port_env*, then *preferred*."""
    if explicit_port is not None:
        return explicit_port
    if port_env is not None:
        source = os.environ if env is None else env
        env_val = source.get(port_env)
        if env_val is not None:
            try:
                parsed = int(env_val)
            except ValueError:
                parsed = None
            if parsed is not None and is_valid_port(parsed):
                return parsed
            logger.warning(
                "Env var %s=%r is not a valid port (1-65535); falling back to preferred port %d.",
                port_env,
                env_val,
                preferred,
            )
    return preferred


def _register_and_announce(
    port: int,
    *,
    caller_package: str,
    host: str,
    url_label: str | None,
) -> None:
    try:
        register_self(_caller_package=caller_package, actual_port=port)
    except Exception as exc:  # noqa: BLE001  # startup continues when optional registry integration fails
        logger.warning(
            "Suite registry registration failed for %r (non-fatal): %s",
            caller_package,
            exc,
        )

    label = url_label if url_label is not None else caller_package
    line = f"🚀 {label} at http://{url_host(host)}:{port}/"
    try:
        print(line)  # noqa: T201  # startup URL is intentional CLI output
    except UnicodeEncodeError:
        # Windows cp1252 redirected stdout cannot encode the emoji; retry plain ASCII.
        print(line.removeprefix("🚀 "))  # noqa: T201  # startup URL is intentional CLI output


def bootstrap_spa(
    *,
    preferred: int,
    caller_package: str,
    port_env: str | None = None,
    host: str = "127.0.0.1",
    url_label: str | None = None,
    explicit_port: int | None = None,
) -> int:
    """Pick a free port, register with the suite, print the URL, and return the port.

    Resolution order: *explicit_port* (when not ``None``) beats *port_env*, which
    beats *preferred*.
    """
    start_port = resolve_start_port(
        preferred=preferred,
        explicit_port=explicit_port,
        port_env=port_env,
    )
    port = find_available_port(preferred=start_port, host=host)
    _register_and_announce(
        port,
        caller_package=caller_package,
        host=host,
        url_label=url_label,
    )
    return port


def bootstrap_spa_socket(
    *,
    preferred: int,
    caller_package: str,
    port_env: str | None = None,
    host: str = "127.0.0.1",
    url_label: str | None = None,
    explicit_port: int | None = None,
) -> BoundSpa:
    """Bind and hold a listening socket, register the port, print the URL, and return both.

    The caller owns ``bound.sock`` and should pass ``sockets=[bound.sock]`` to
    uvicorn, closing the socket on exit.
    """
    start_port = resolve_start_port(
        preferred=preferred,
        explicit_port=explicit_port,
        port_env=port_env,
    )
    sock = bind_listening_socket(preferred=start_port, host=host)
    try:
        port = int(sock.getsockname()[1])
        _register_and_announce(
            port,
            caller_package=caller_package,
            host=host,
            url_label=url_label,
        )
        return BoundSpa(port=port, sock=sock)
    except BaseException:
        sock.close()
        raise
