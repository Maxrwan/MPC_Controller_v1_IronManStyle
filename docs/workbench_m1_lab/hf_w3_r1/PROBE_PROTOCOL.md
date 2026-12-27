# HF-W3-R1 diagnostic comparisons

Use the retained C2 event grid from reset through 302461482 ns, including
its exact native latch times and both commands. C1 and C2 reset to the same
canonical vector. Keep the C2 force inversion, stock tire laws, L2 1 ms
substep limit, Mode A sampled steering and reset routine. Run four
optimizer-free traces serially: C2 reproduction, C2 with SlipX Open in
place of Spool, C2 with both relaxation lengths reduced from 0.045 m to
0.015 m, and the independent C1 V2 plant driven by C2's inputs. The positive
relaxation length is a one-third sensitivity case, with a local time constant
of about 5–6 ms at retained speeds. It retains the stock rate equation and
sits within the 1 ms RK4 stability range for this episode. It is not a
zero-lag approximation or a proposed tire parameter.

Require the reproduced C2 states and applied command history to agree within
1e-9 in each state component's SI unit and exactly in command and timestamp.
Keep existing force and plant validity checks. Stop on a failed trace or at
the 120 s aggregate wall cap. Each trace is limited to 0.302461482 simulated s.
Preserve any partial output. No planning or controller execution.

Compare startup yaw and heading, maximum yaw separation and yaw at the
failed stitch. Use the V2 trace driven by C2 commands to isolate command
differences from plant substitution. Report progress, lateral position and
per-model terminal yaw against the same retained plan node. Compare
differential and relaxation changes against the same C2 baseline. Rank an
effect as dominant for this episode if it closes more than half of the
common-input terminal V2–C2 yaw gap and exceeds the alternate single-change
effect, supported by the retained moment reconstruction and early matched
reset derivative. Do not interpret a replay crossing below the frozen
activation limit as passing authority. Compare actual and geometric-lag
forces algebraically on retained states to bound the local lag effect without
integrating a modified model. Report contributions as conditional on the
applied history and do not add the single-change effects as independent terms.
