# Prospective time-aware ASAP-R method

For recurring release i, set `estimate_i` to 0.150 s until a completed
recurring preparation is available. Subsequently it is the median of up to
five prior completed release-to-commit logical durations. The existing
rolling estimator has a 0.300 s cap. At release, fix
`t_stitch_i = t_release_i + estimate_i + 0.040 s`. The ending clock for each
logical observation covers the entire simulated preparation, including
optimization, admission and gain construction. Update the estimator only
after a successful commitment, and release the next preparation at that
same timestamp. Physical activation stays at the immutable prospective
stitch. Reject late results even if the earlier packet retains horizon.

The cyclic logical durations are 0.143, 0.164, 0.136, 0.167, 0.152,
0.146, 0.161 and 0.138 s, prospectively chosen to vary around the original
150 ms test condition and exercise sub-grid scheduling. These durations
model complete logical availability. Host computation is separately
measured and is descriptive. The scheduler exposes the current sample
only after selecting the stitch and preparing the packet. The estimator
sees earlier completed samples only. Gated startup keeps the existing
prepositioning and initial bound because there is no earlier nominal knot.

At the prospective stitch, select the immutable committed prefix and
take its left-limit nominal command and preceding original input knot.
Set `dt_steering = t_stitch - t_knot` and constrain the first steering
increment in `[-0.9 dt_steering, +0.9 dt_steering]` rad. At an exact
internal knot the left-limit command is the previous interval's command,
which has a full 100 ms allowance. A fractional knot uses its elapsed
part only. The per-request bound is active during the existing symbolic
solve and the independent raw and restored admission checks, then restored.
Later rows retain their exact bounds. The tracker still enforces the
physical command-rate limit with the 5 ms application delay.

This is a consistency correction to a sampled nominal input sequence.
Nominal feedforward still has zero-order hold jumps. The experiment
measures whether the correction improves observed physical tracking.

The only scheduled runs are a single 8 s short screen and one conditional
40 s nominal attempt, starting from the same physical initial state and
same complete timing sequence. A failed short screen or insufficient
remaining budget closes the full-lap gate.
