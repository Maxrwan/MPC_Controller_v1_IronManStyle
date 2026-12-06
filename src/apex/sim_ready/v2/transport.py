"""Bounded AF_UNIX JSON-lines request/reply. Stdlib only; Python 3.10 compatible."""

import os
import socket
from pathlib import Path
from time import perf_counter

from .wire import MAX_MESSAGE, SCHEMA, InterfaceError, encode, fields, strict_loads

METHODS = {
    "identity",
    "load_reference",
    "initialize",
    "enable",
    "step",
    "report_application",
    "withdraw_reference",
    "diagnostics",
    "inhibit",
    "close",
    "reset",
    "record_truth",
}


def receive(stream):
    payload = stream.readline(MAX_MESSAGE + 1)
    if not payload or not payload.endswith(b"\n") or len(payload) > MAX_MESSAGE:
        raise InterfaceError("TRANSPORT_EOF_OR_SIZE_LIMIT")
    return strict_loads(payload)


class Client:
    def __init__(self, path, *, timeout=30):
        self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.socket.settimeout(timeout)
        self.socket.connect(str(path))
        self.stream = self.socket.makefile("rwb", buffering=0)
        self.sequence = 0

    def call(self, method, *args):
        if method not in METHODS:
            raise InterfaceError("METHOD_NOT_ALLOWED")
        self.sequence += 1
        self.socket.sendall(
            encode(
                {
                    "schema": SCHEMA,
                    "request_id": self.sequence,
                    "method": method,
                    "args": list(args),
                }
            )
        )
        reply = receive(self.stream)
        if reply.get("request_id") != self.sequence or reply.get("schema") != SCHEMA:
            raise InterfaceError("RESPONSE_IDENTITY")
        if "error" in reply:
            raise InterfaceError(reply["error"])
        return reply["result"]

    def close(self):
        self.stream.close()
        self.socket.close()


def serve_once(path, control, *, timeout=30, max_requests=50000, max_seconds=180):
    """One connection per session; EOF/timeout inhibits and closes, with no reconnect replay."""
    path = Path(path)
    if path.exists():
        raise InterfaceError("SOCKET_PATH_ALREADY_EXISTS")
    if not path.parent.is_dir() or path.parent.stat().st_mode & 0o077:
        raise InterfaceError("PRIVATE_SOCKET_DIRECTORY_REQUIRED")
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.settimeout(timeout)
    started = perf_counter()
    bound = False
    try:
        server.bind(str(path))
        bound = True
        os.chmod(path, 0o600)
        server.listen(1)
        connection, _ = server.accept()
        with connection:
            connection.settimeout(timeout)
            with connection.makefile("rwb", buffering=0) as stream:
                previous = 0
                for _ in range(max_requests):
                    if perf_counter() - started > max_seconds:
                        raise InterfaceError("TRANSPORT_WALL_LIMIT")
                    request = receive(stream)
                    fields(request, ("schema", "request_id", "method", "args"))
                    if (
                        request["schema"] != SCHEMA
                        or type(request["request_id"]) is not int
                        or request["request_id"] != previous + 1
                        or request["method"] not in METHODS
                        or not isinstance(request["args"], list)
                    ):
                        raise InterfaceError("TRANSPORT_REQUEST_IDENTITY")
                    previous = request["request_id"]
                    result = getattr(control, request["method"])(*request["args"])
                    connection.sendall(
                        encode({"schema": SCHEMA, "request_id": previous, "result": result})
                    )
                    if request["method"] == "close":
                        return
                raise InterfaceError("TRANSPORT_REQUEST_LIMIT")
    except Exception as error:
        control.inhibit("TRANSPORT_FAILURE:" + type(error).__name__ + ":" + str(error))
        raise
    finally:
        try:
            control.close("TRANSPORT_ENDED_OWNER_MUST_STOP_PHYSICS")
        finally:
            server.close()
            if bound and path.exists():
                path.unlink()
