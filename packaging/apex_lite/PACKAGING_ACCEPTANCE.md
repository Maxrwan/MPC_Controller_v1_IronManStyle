# Packaging acceptance

**PASS — non-actuating package acceptance.** This check concerns transfer and
installation layout. It does not qualify the Pi, the ROS graph on the
vehicle, the firmware or the physical vehicle.

| Recipient check | Result |
| --- | --- |
| Fresh extraction outside the original checkout | Outer archive SHA-256 and every extracted payload file matched their manifests. All package documentation links resolved. |
| Runtime preservation | All 14 shipped runtime and synthetic reference/configuration files matched accepted commit `453c1a469973e2e2b672f93215a279977082c437` byte for byte. The original acceptance report and prospective criteria were included verbatim. |
| Offline entry points | Autonomous, SID, manual and SID export returned their help from a clean shell. The installer reported the missing Humble environment without running a build. The software-only config refused live launch. The unapproved physical template failed preflight. |
| Offline command preview | Validated the reference digest, geometry and SID example, applied the accepted command limiter and produced the documented Ackermann-shaped output without ROS. |
| Python and ROS package layout | The manifest declares its dependencies, the Ament resource index and package data installed, and colcon built the package in an isolated workspace. Its Bash overlay and all installed entry points worked with `--help`. |
| Schemas and examples | StateEstimate example field names matched the pinned message definition. The accepted validators decoded state, status and native latch fixtures. Checked active and neutral Ackermann examples, optional observation and Trigger examples, and the separation of original timestamps, targets and physical observations. |
| Independent recipient review | A reviewer extracted the candidate independently, checked relative links, Bash syntax in the operating examples, executable modes, checksum layers and exact accepted bytes. The Pi instructions now clarify how to avoid duplicate packages in a pre-existing Perception workspace. |
| Deployment blockers | Required owner inputs, genuine E-stop readiness, hardware watchdog/braking validation and native force-per-mass realization are explicit in the [commissioning checklist](COMMISSIONING_CHECKLIST.md) and the [departmental summary](DEPARTMENTAL_INTERFACES.md). |

The transfer checks used an ARM64 macOS host with Python 3.12 and isolated
colcon packages. The package entry points were exercised in non-actuating
modes. No live ROS nodes or services were invoked and no Raspberry Pi,
firmware or hardware tests were run. The Pi commands were checked against
the pinned upstream Perception launch, Docker setup and message definitions.

The **93 focused tests**, **16 bridge tests**, **4.875 s** straight result,
**19.850 s** offset-start circle result, and standalone software bridge
probe are retained evidence. They were not repeated during packaging.
[Software evidence](VERIFICATION.md) · [Prospective tolerances](VERIFICATION_PLAN.md)
