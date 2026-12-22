"""Public APEX M1 Simulation SDK facade and the Simulation AF_UNIX worker."""

import argparse
import json
import os
import socket
import sys
from dataclasses import asdict
from time import monotonic_ns

from _apex_sdk.integrity import verify_installation

__all__ = ["open_session"]

THREAD_SETTINGS = (
    "OPENBLAS_NUM_THREADS",
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "BLIS_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
)


def _set_single_thread():
    for name in THREAD_SETTINGS:
        os.environ[name] = "1"


def _open_session(**configuration):
    from _apex_sdk.session import Simulation
    from threadpoolctl import threadpool_info, threadpool_limits

    # Apply to already-loaded pools and recheck after loading the pinned plugin.
    threadpool_limits(limits=1)
    session = Simulation(**configuration)
    threadpool_limits(limits=1)
    pools = threadpool_info()
    if any(pool["num_threads"] != 1 for pool in pools):
        session.close(configuration["now_ns"])
        raise ValueError("SDK_NUMERICAL_THREAD_LIMIT")
    if configuration.get("log") is not None:
        configuration["log"]("numerical_pools", mapped=pools)
    return session


def open_session(
    *,
    now_ns,
    epoch,
    frame="map",
    clock="nominal-simulation",
    endpoint_id="gym-native",
    latch_producer="gym-native",
    feedback_source="ground_truth",
    wake_owner=None,
):
    """Open one SDK session in a dedicated process with one serialized owner.

    Use service() at the exact returned event times. An external selector and
    endpoint own decisions and native receipts. See the distribution README.
    """
    _set_single_thread()
    verify_installation()
    return _open_session(
        now_ns=now_ns,
        epoch=epoch,
        frame=frame,
        clock=clock,
        endpoint_id=endpoint_id,
        latch_producer=latch_producer,
        feedback_source=feedback_source,
        wake_owner=wake_owner,
    )


def _worker(sock, epoch, origin, log, *, synthetic_selector, exploratory_diagnostics):
    from apex_sdk_ipc import ProtocolError, receive, send

    manifest = verify_installation()
    from apex.control.m1.simulation_wire import fields

    session = _open_session(
        now_ns=origin, epoch=epoch, log=log, exploratory_diagnostics=exploratory_diagnostics
    )
    seq, now, reset = 0, origin, False
    offer = None
    try:
        send(
            sock,
            dict(
                ready=True,
                epoch=epoch,
                session=session.session_id,
                identity=manifest["wire_identity"],
            ),
        )
        while True:
            try:
                message = receive(sock)
            except ProtocolError as error:
                if str(error) == "disconnected peer":
                    return
                raise
            time_ns = message.get("time_ns")
            if (
                message.get("epoch") != epoch
                or type(message.get("seq")) is not int
                or message["seq"] != seq
                or type(time_ns) is not int
                or time_ns < now
            ):
                raise ProtocolError("IPC_IDENTITY_SEQUENCE_OR_TIME")
            op = message.get("op")
            now = time_ns
            reply = dict(epoch=epoch, seq=seq)
            seq += 1
            required = ("epoch", "seq", "time_ns", "op")
            try:
                if op == "hold":
                    fields(message, required + ("hold",))
                    session.observe_startup_hold(message["hold"], now)
                elif op == "tick":
                    fields(message, required, ("feedback",))
                    feedback = message.get("feedback")
                    selected = None
                    if not reset:
                        if feedback is not None and not session.observe_ground_truth(feedback, now):
                            raise ValueError("SDK_FEEDBACK_UNADMITTED")
                        update = session.service(now)
                        if update is not None:
                            offer = update
                            if synthetic_selector:
                                selected = offer.valid_until_ns
                                if not session.select(offer, now, valid_until_ns=selected):
                                    raise ValueError("SDK_SYNTHETIC_SELECTION_UNADMITTED")
                            reply["proposal"] = asdict(offer)
                    status = session.diagnostics()
                    if reset:
                        status = {**status, "halted": False, "status": "RESET"}
                    reply.update(status, selected_until_ns=selected)
                elif op == "select" and not synthetic_selector:
                    fields(message, required + ("proposal_ns", "valid_until_ns"))
                    if offer is None or message["proposal_ns"] != offer.stamp_ns:
                        raise ValueError("SDK_SELECTION_OFFER_MISMATCH")
                    if not session.select(offer, now, valid_until_ns=message["valid_until_ns"]):
                        raise ValueError("SDK_SELECTION_UNADMITTED")
                    reply["selected_until_ns"] = message["valid_until_ns"]
                elif op == "permit":
                    fields(message, required)
                    reply.update(session.prepare_application(now))
                elif op == "receipt":
                    fields(message, required + ("receipt",))
                    session.acknowledge(message["receipt"], now)
                elif op == "reset":
                    fields(message, required)
                    session.reset(now)
                    reset = True
                elif op == "close":
                    fields(message, required)
                    session.close(now)
                    send(sock, dict(reply, closed=True))
                    return
                else:
                    raise ValueError("SDK_UNSUPPORTED_OPERATION")
            except (ValueError, TypeError, RuntimeError, KeyError) as error:
                reply = dict(epoch=epoch, seq=seq - 1, error=str(error))
                # Unknown operation or invalid command fails closed while
                # keeping reset/close diagnostics available to the parent.
                if not reset:
                    session.close(now)
            send(sock, reply)
    finally:
        session.close(now)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fd", required=True, type=int, help="inherited AF_UNIX socketpair descriptor"
    )
    parser.add_argument("--epoch", required=True)
    parser.add_argument(
        "--origin", required=True, type=int, help="genuine reset time in integer ns"
    )
    parser.add_argument(
        "--synthetic-selector",
        action="store_true",
        help="explicit legacy lockstep nominal-selection fixture",
    )
    parser.add_argument(
        "--exploratory-diagnostics",
        action="store_true",
        help="record numerical warnings in the isolated synthetic fixture",
    )
    args = parser.parse_args()
    if args.exploratory_diagnostics and not args.synthetic_selector:
        parser.error("--exploratory-diagnostics requires --synthetic-selector")
    _set_single_thread()

    # Parent is the sole owner of simulation time. Work wall time is only evidence.
    def log(event, **fields):
        print(
            json.dumps(dict(event=event, wall_ns=monotonic_ns(), **fields), allow_nan=False),
            flush=True,
        )

    with socket.socket(fileno=args.fd) as peer:
        _worker(
            peer,
            args.epoch,
            args.origin,
            log,
            synthetic_selector=args.synthetic_selector,
            exploratory_diagnostics=args.exploratory_diagnostics,
        )


if __name__ == "__main__":
    sys.exit(main())
