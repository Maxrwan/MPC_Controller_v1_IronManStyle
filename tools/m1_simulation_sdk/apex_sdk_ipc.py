"""Simulation's 64 KiB AF_UNIX framing and peer lifecycle. Python 3.10 stdlib only."""

import json
import struct
import subprocess
import time

MAX_FRAME = 65536


class ProtocolError(ValueError):
    pass


def _exact(sock, size):
    chunks = []
    while size:
        part = sock.recv(size)
        if not part:
            raise ProtocolError("disconnected peer")
        chunks.append(part)
        size -= len(part)
    return b"".join(chunks)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ProtocolError("duplicate JSON key")
        result[key] = value
    return result


def _nonfinite(value):
    raise ProtocolError(f"nonfinite JSON constant: {value}")


def receive(sock):
    size, = struct.unpack("!I", _exact(sock, 4))
    if not 1 <= size <= MAX_FRAME:
        raise ProtocolError("invalid frame size")
    try:
        obj = json.loads(_exact(sock, size), object_pairs_hook=_unique, parse_constant=_nonfinite)
    except (UnicodeError, ValueError) as error:
        raise ProtocolError("malformed frame") from error
    if not isinstance(obj, dict):
        raise ProtocolError("expected object")
    return obj


def send(sock, obj):
    try:
        data = json.dumps(obj, allow_nan=False, separators=(",", ":")).encode()
    except (TypeError, ValueError) as error:
        raise ProtocolError("invalid JSON") from error
    if not 1 <= len(data) <= MAX_FRAME:
        raise ProtocolError("invalid frame size")
    sock.sendall(struct.pack("!I", len(data)) + data)


class Peer:
    """Use with a socket, process, epoch, sequence and logger owned by the launcher."""

    def call(self, op, now_ns, **payload):
        start = time.monotonic()
        send(self.sock, dict(epoch=self.epoch, seq=self.seq, op=op, time_ns=now_ns, **payload))
        reply = receive(self.sock)
        if reply.get("epoch") != self.epoch or type(reply.get("seq")) is not int or reply["seq"] != self.seq:
            raise ProtocolError("reply ordering")
        self.seq += 1
        self.log("ipc", op=op, time_ns=now_ns, wall_s=time.monotonic() - start, reply=reply)
        if "error" in reply:
            raise ValueError(reply["error"])
        return reply

    def cleanup(self):
        self.sock.close()
        for action in (None, self.process.terminate, self.process.kill):
            if action is not None and self.process.poll() is None:
                action()
            try:
                self.process.wait(timeout=3)
                return
            except subprocess.TimeoutExpired:
                pass
        raise RuntimeError("worker cleanup timeout")
