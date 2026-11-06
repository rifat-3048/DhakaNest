"""Block network operations while allowing Python's internal Windows socketpair."""

from contextlib import contextmanager
from contextvars import ContextVar
import socket
from unittest.mock import patch


@contextmanager
def offline():
    original_connect = socket.socket.connect
    original_pair = socket.socketpair
    creating_pair = ContextVar("stage21_internal_socketpair", default=False)

    def connect(sock, address):
        # Windows implements socketpair via an ephemeral loopback connection.
        # Only the dynamic extent of that standard-library call is permitted;
        # arbitrary localhost services (including MongoDB) remain blocked.
        if creating_pair.get() and isinstance(address, tuple) and address[0] in {"127.0.0.1", "::1"}:
            return original_connect(sock, address)
        raise RuntimeError("Stage2.1 external/local-service network prohibited")

    def pair(*args, **kwargs):
        token = creating_pair.set(True)
        try:
            return original_pair(*args, **kwargs)
        finally:
            creating_pair.reset(token)

    with patch("socket.socket.connect", connect), patch("socket.socket.connect_ex", side_effect=RuntimeError("Stage2.1 network prohibited")), patch("socket.socketpair", pair):
        yield
