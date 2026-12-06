"""Run the admitted Control service. Mount a private AF_UNIX directory into the sidecar."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--revision", required=True)
    p.add_argument("--source-manifest-sha", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--socket", required=True)
    a = p.parse_args()
    from apex.sim_ready.v2.runtime import open_control
    from apex.sim_ready.v2.transport import serve_once

    config = json.loads((ROOT / "configs/sim_ready/v2/levine_100hz.json").read_text())
    control, evidence, admission = open_control(
        ROOT,
        "/usr/local/lib/python3.12/site-packages",
        revision=a.revision,
        source_manifest_sha=a.source_manifest_sha,
        output=a.output,
        configuration=config,
    )
    disposition = {"status": "SERVICE_CLOSED", "external_owner_must_confirm_stop": True}
    try:
        serve_once(a.socket, control)
    except Exception as error:
        disposition = {
            "status": "FAIL",
            "reason": type(error).__name__ + ":" + str(error),
            "external_owner_must_confirm_stop": True,
        }
        raise
    finally:
        control.close("SERVICE_EXIT")
        control.evidence.finalize(disposition)
