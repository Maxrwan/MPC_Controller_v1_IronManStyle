# A1-JIT recovery execution contract

Primary accepted A1-EXT delivery `b83f07f39387411b75041cf2af41d5a78b1750f0` and
authorized a separate local recovery on 14 December 2026. The earlier 35-second
timeout and its evidence remain part of that delivery.

Run O2 first with explicit strict floating-point flags, the existing CasADi shell
importer and unchanged IPOPT options. Only an observed compiler timeout or
measured compiler memory limit permits a single O1 retry. The 300 seconds cover
the compiler and linker together. Two 420-second worker envelopes fit within
900 seconds. Each attempt has an exclusive identity. Reserve 4 GiB plus the
512 MiB projected output allowance and monitor the original 1 GiB floor.
Keep compiler temporary files inside the attempt folder. Stop for compiler
memory pressure if available memory drops below 1 GiB or the compiler process
tree exceeds half of physical RAM.

After a successful build, use the three retained G2G10 contexts for straight,
braking and corner entry. Restore each retained warm seed for six matched
calls per context and configuration. Record the true first backend call separately
and use the rest as recurring observations. Retain the real combined timing from
controller preparation through gain construction. Record tracker and clipping
costs separately. Reuse the same compiled backend throughout the local comparison.
There is no plant evolution.

The parity thresholds for objective, states, inputs and oracle evaluations come
from the prior `final_readiness/CHECK_PLAN.json`. Compare gradient, Jacobian and
Lagrangian Hessian at the same decision, parameters and multipliers using the
oracle tolerance. Gain comparison uses 1e-5 absolute and 1e-7 relative.
Require existing optimizer admission and identical input requests for each pair.
Retain each invocation and its exit diagnostics. Report mean, median and maximum
as descriptive timings. C-JIT requires passing the complete comparison to be
included in any future target package.
