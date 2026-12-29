# APEX Lite 0.1.0 commissioning package

APEX Lite runs one of three standalone ROS 2 command sources on a Raspberry Pi
commissioning host. It follows a local reference, replays a prescribed SID
maneuver, or accepts live commands from a terminal. It reads the Perception
state estimate and sends steering and native longitudinal effort to the ESP
bridge. It does not require the primary APEX controller or its checkout.

**Software provisionally accepted for handover. Physical operation needs separate
authorization and the releases in the [commissioning checklist](COMMISSIONING_CHECKLIST.md).**
Start with [Quick start](QUICK_START.md). It covers archive verification,
offline command inspection, installation, measurement-only checkout, and the
order for a future authorized session.

| Document | Contents |
| --- | --- |
| [Deployment](DEPLOYMENT.md) | Pi image, external dependencies, USB connections, ROS environment, and node launch order |
| [Configuration](CONFIGURATION.md) | Physical template, parameter ownership, limits, units, and approval |
| [Interface contract](INTERFACE_CONTRACT.md) | Exact ROS messages, clock, frame, freshness, and command semantics |
| [Departmental interface summary](DEPARTMENTAL_INTERFACES.md) | Forwardable Perception, Embedded, and Control checklist |
| [Controller](CONTROLLER.md) | Pure Pursuit, native force-per-mass control, startup, and limits |
| [SID and manual guide](SID_GUIDE.md) | Maneuvers, input syntax, operating prerequisites, and termination |
| [Data recording](DATA_RECORDING.md) | JSONL records, measurement availability, and offline conversion |
| [Troubleshooting](TROUBLESHOOTING.md) | Read-only diagnostic commands and corrective actions |
| [Verification](VERIFICATION.md) and [acceptance](PACKAGING_ACCEPTANCE.md) | Retained software evidence and transfer checks |
| [Handoff](HANDOFF.md) and [release identity](RELEASE.json) | Source revisions, deployment status, and items for department owners |

Use `configs/apex_lite/example.json` with the offline preview. Physical work
uses a separately approved configuration based on
`configs/apex_lite/physical.template.json`. The example and blank template
are deliberately ineligible for a live commissioning session. The archive
contains source and launchers. The required upstream ROS packages and hardware
are identified in [Deployment](DEPLOYMENT.md).
