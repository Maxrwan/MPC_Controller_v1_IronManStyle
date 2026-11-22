"""Original gated startup preposition, observed before simulation motion begins."""

from apex.preintegration import validation as v
from apex.preintegration.records import Output


class StartupPreposition:
    def check_startup_preposition(self, feedback, now):
        """Expose only accepted startup.controls[0] for a distinct prelaunch latch."""
        try:
            self._live()
            if (
                now != 0
                or feedback.time != 0
                or self._prepositioned
                or self._prelaunch_checked is not None
                or self._pending is not None
            ):
                raise v.BoundaryError("STARTUP_PREPOSITION_CONTEXT")
            packet = self.session.buffer.active
            if packet is None or packet.plan_id != 0 or self._plan_id != 1:
                raise v.BoundaryError("ACCEPTED_STARTUP_REQUIRED")
            x = self.session._check(feedback, now)
            v.authority(packet, now)
            tracker = self.session.components.tracker
            command = v.command(packet.controls[0], tracker.lower, tracker.upper)
            self.session.components.validator(x, command)
            checked = Output(
                "VALID_NOMINAL",
                self.session.session_id,
                now,
                command=tuple(command),
                proposal_id=0,
                plan_id=0,
                sample_id=feedback.sample_id,
                stage="startup_preposition_checked",
                requested=tuple(command),
            )
            self._prelaunch_checked = checked
            self.session._event(
                "startup_preposition_checked",
                now,
                "VALID_NOMINAL",
                command=checked.command,
                unmodelled_prelaunch=True,
            )
            return checked
        except Exception as error:
            return self._fail("startup_preposition_checked", now, error)

    def observe_startup_preposition(self, report, feedback, now, *, prelaunch_wall_seconds):
        """Caller reports the actual preposition; this is not a moving rate exception.

        Simulation must hold its motion gate closed. Unmodelled prelaunch wall
        duration is recorded explicitly, as in the original gated startup.
        """
        try:
            self._live()
            if now != 0 or self._prepositioned or self._prelaunch_checked is None:
                raise v.BoundaryError("STARTUP_PREPOSITION_CONTEXT")
            duration = v.number(prelaunch_wall_seconds, "PRELAUNCH_WALL")
            self._validate_report(report, self._prelaunch_checked, feedback, now)
            self.session._check(feedback, now)
            self._adopt_report(report)
            self._prepositioned, self._prelaunch_checked = True, None
            self.session._event(
                "startup_preposition_observed",
                now,
                "OBSERVED_BY_CALLER",
                command=self.applied,
                endpoint_id=report.endpoint_id,
                application_id=report.application_id,
                unmodelled_prelaunch_wall_seconds=duration,
            )
            return Output(
                "OBSERVED_BY_CALLER",
                self.session.session_id,
                now,
                stage="startup_preposition_observed",
            )
        except Exception as error:
            return self._fail("startup_preposition_observed", now, error)
