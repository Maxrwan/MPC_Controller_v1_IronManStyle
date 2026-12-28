"""Read steering_rad and native a_cmd_mps2 pairs from standard input."""

import argparse
import os
import select
from math import isfinite

from .control import Command, Finished


class Manual:
    def __init__(self, fd, ttl, initial_timeout):
        if not isfinite(ttl) or not 0 < ttl <= 2:
            raise ValueError("manual TTL must be positive and at most 2 s")
        self.fd, self.ttl, self.initial_timeout = fd, ttl, initial_timeout
        self.pending = b""
        self.latest = None

    def poll(self, elapsed, accept):
        if not select.select([self.fd], [], [], 0)[0]:
            return
        chunk = os.read(self.fd, 4096)
        if not chunk:
            raise Finished("manual_input_closed")
        lines = (self.pending + chunk).split(b"\n")
        tail = lines.pop()
        self.pending = tail if accept else b""
        if len(tail) > 256 or any(len(line) > 256 for line in lines):
            raise Finished("invalid_manual_input")
        if accept and (
            sum(bool(line.strip()) for line in lines) > 1
            or select.select([self.fd], [], [], 0)[0]
        ):
            raise Finished("manual_input_backlog")
        for line in lines:
            if line.strip() == b"quit":
                raise Finished("operator_stop")
            if not accept or not line.strip():
                continue
            try:
                delta, effort = map(float, line.split())
                if not all(map(isfinite, (delta, effort))):
                    raise ValueError
            except ValueError as exc:
                raise Finished("invalid_manual_input") from exc
            self.latest = (elapsed, Command(delta, effort))

    def request(self, elapsed, _state, _latch):
        self.poll(elapsed, True)
        if self.latest is None:
            if elapsed >= self.initial_timeout:
                raise Finished("manual_initial_input_timeout")
            return Command(0.0, 0.0)
        issued, command = self.latest
        if elapsed >= issued + self.ttl:
            raise Finished("manual_command_expired")
        return command


def main():
    from .runtime import common_arguments, run

    parser = argparse.ArgumentParser(description=__doc__)
    common_arguments(parser)
    parser.add_argument("--ttl", type=float, required=True)
    args = parser.parse_args()
    if not os.isatty(0):
        parser.error("manual commands require an interactive terminal")
    manual = Manual(0, args.ttl, args.ready_timeout)
    return run(args, manual, {"manual_ttl_s": args.ttl}, poll_wait=manual.poll)


if __name__ == "__main__":
    raise SystemExit(main())
