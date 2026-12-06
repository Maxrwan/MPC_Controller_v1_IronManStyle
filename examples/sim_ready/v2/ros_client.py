"""ROS-side stdlib bridge: no NumPy/CasADi, estimator and latch remain external.

Call cycle from the owner's authentic 100Hz clock callback; do not run an extra timer.
The owner supplies canonical named state, original sample identity and exact latch adapter.
"""

from apex.sim_ready.v2.transport import Client


class ROSControlBridge:
    def __init__(self, socket_path, actuator):
        self.client, self.actuator = Client(socket_path), actuator
        self.enabled = False

    def initialize(self, reference, initial_feedback, actual_input, *, prelaunch_wall_seconds):
        loaded = self.client.call("load_reference", reference)
        if loaded["status"] != "REFERENCE_LOADED":
            raise ValueError(loaded)
        result = self.client.call("initialize", initial_feedback, actual_input)
        if result["status"] != "STARTUP_PREPOSITION_REQUIRED":
            raise ValueError(result)
        report = self.actuator.apply(
            result["output"], prelaunch_wall_seconds=prelaunch_wall_seconds
        )
        accepted = self.client.call("report_application", report)
        if accepted["status"] != "APPLICATION_RECORDED":
            raise ValueError(accepted)

    def enable(self):
        result = self.client.call("enable")
        if result["status"] != "ENABLED":
            raise ValueError(result)
        self.enabled = True

    def cycle(self, canonical_feedback):
        if not self.enabled:
            raise ValueError("External motion gate is not enabled")
        try:
            result = self.client.call("step", canonical_feedback)
            if result["status"] != "VALID_NOMINAL":
                self.enabled = False
                return result
            report = self.actuator.apply(result["output"])
            result = self.client.call("report_application", report)
            if result["status"] != "APPLICATION_RECORDED":
                self.enabled = False
            return result
        except Exception:
            self.enabled = False
            raise

    def close(self):
        try:
            return self.client.call("close", "EXTERNAL_OWNER_ENDED")
        finally:
            self.enabled = False
            self.client.close()
