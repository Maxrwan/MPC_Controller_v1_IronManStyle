"""Shared startup grant wire format. Selection and authorization belong to Supervisor."""

import json
from dataclasses import asdict, dataclass

from .native import NS


@dataclass(frozen=True)
class LaunchGrant:
    launch_id: str
    issued_ns: int
    expires_ns: int
    profile_sha256: str

    def encode(self, *, active=True, reason="AUTHORIZED"):
        return json.dumps(
            {
                "schema": "apex.supervisor.startup/1",
                **asdict(self),
                "active": active,
                "reason": reason,
            }
        )

    @classmethod
    def parse(cls, data, now_ns, profile):
        wire = json.loads(data)
        grant = cls(**{key: wire[key] for key in cls.__dataclass_fields__})
        active = wire["active"]
        if (
            wire["schema"] != "apex.supervisor.startup/1"
            or type(active) is not bool
            or not isinstance(grant.launch_id, str)
            or not grant.launch_id
            or grant.profile_sha256 != profile.sha256
            or type(grant.issued_ns) is not int
            or type(grant.expires_ns) is not int
            or not 0 < grant.issued_ns <= now_ns
            or not 0
            < grant.expires_ns - grant.issued_ns
            <= round(profile.startup["max_duration_s"] * NS)
            or (active and now_ns >= grant.expires_ns)
        ):
            raise ValueError("invalid startup grant")
        return grant, active
