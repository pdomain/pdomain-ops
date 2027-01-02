"""Tests for port selection helpers."""

from __future__ import annotations

import logging
import socket
import sys

import pytest

from pdomain_ops.suite.ports import bind_listening_socket, find_available_port, url_host


def _bind_port(port: int, host: str = "127.0.0.1") -> socket.socket:
    """Bind a real socket to reserve the port; caller must close it."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0)
    sock.bind((host, port))
    return sock


def _find_free_port(host: str = "127.0.0.1") -> int:
    """Ask the OS for an ephemeral free port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, 0))
        return s.getsockname()[1]


class TestFindAvailablePort:
    """Unit tests for find_available_port."""

    def test_returns_preferred_when_free(self) -> None:
        """Returns preferred port when nothing is bound there."""
        port = _find_free_port()
        result = find_available_port(port)
        assert result == port

    def test_returns_next_when_preferred_taken(self) -> None:
        """Returns preferred+1 when preferred is already bound."""
        port = _find_free_port()
        sock = _bind_port(port)
        try:
            result = find_available_port(port)
            assert result == port + 1
        finally:
            sock.close()

    def test_raises_when_max_attempts_exhausted(self) -> None:
        """Raises RuntimeError when max_attempts=1 and preferred is taken."""
        port = _find_free_port()
        sock = _bind_port(port)
        try:
            with pytest.raises(RuntimeError, match="free port"):
                find_available_port(port, max_attempts=1)
        finally:
            sock.close()

    def test_walks_multiple_hops(self) -> None:
        """Walks more than 1 hop when consecutive ports are taken."""
        base = _find_free_port()
        sock0 = _bind_port(base)
        sock1 = _bind_port(base + 1)
        try:
            result = find_available_port(base)
            assert result == base + 2
        finally:
            sock0.close()
            sock1.close()

    def test_accepts_custom_host(self) -> None:
        """Works with an explicit host argument (127.0.0.1)."""
        port = _find_free_port(host="127.0.0.1")
        result = find_available_port(port, host="127.0.0.1")
        assert result == port

    def test_returned_port_is_bindable(self) -> None:
        """The returned port can actually be bound by the caller."""
        port = _find_free_port()
        result = find_available_port(port)
        # Verify we can bind it — no OSError means the probe socket was closed
        sock = _bind_port(result)
        sock.close()

    def test_logs_warning_when_moving_to_another_port(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        port = _find_free_port()
        sock = _bind_port(port)
        try:
            with caplog.at_level(logging.WARNING, logger="pdomain_ops.suite.ports"):
                result = find_available_port(port)
            assert result == port + 1
            assert str(port) in caplog.text
            assert str(result) in caplog.text
        finally:
            sock.close()


class TestBindListeningSocket:
    def test_holds_port_against_rival_binders(self) -> None:
        sock = bind_listening_socket(0)
        try:
            port = int(sock.getsockname()[1])
            assert sock.get_inheritable() is True
            for reuse in (0, 1):
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as rival:
                    rival.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, reuse)
                    with pytest.raises(OSError):
                        rival.bind(("127.0.0.1", port))
        finally:
            sock.close()

    @pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux TIME_WAIT reuse")
    def test_reuses_time_wait_port_on_linux(self) -> None:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", 0))
        tw_port = int(srv.getsockname()[1])
        srv.listen(1)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as cli:
            cli.connect(("127.0.0.1", tw_port))
            conn, _ = srv.accept()
            conn.close()
            srv.close()
            cli.recv(1)

        held = bind_listening_socket(tw_port, max_attempts=1)
        try:
            assert int(held.getsockname()[1]) == tw_port
        finally:
            held.close()

    def test_walk_stops_cleanly_at_65535(self) -> None:
        sock = None
        try:
            try:
                sock = bind_listening_socket(65535, max_attempts=10)
            except RuntimeError:
                return
            assert int(sock.getsockname()[1]) == 65535
        finally:
            if sock is not None:
                sock.close()

    def test_url_host_brackets_ipv6(self) -> None:
        assert url_host("::1") == "[::1]"
        assert url_host("[::1]") == "[::1]"
        assert url_host("127.0.0.1") == "127.0.0.1"
