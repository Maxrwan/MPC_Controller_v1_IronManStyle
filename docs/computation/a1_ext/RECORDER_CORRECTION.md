# Separate experimental recorder correction

Accepted A1-Pi source5211673 and Verificationddba668 retain their original
evidence and acknowledged limitation. In this WORK, the only changed accepted
Pi source is `experiments/a1_pi/benchmark.py::BackendClock`.

Both wall and process clocks stop immediately on backend return or raise,
before request/answer float64 serialization. The exception path now preserves
the unchanged request, exception type/message and elapsed times, then rethrows
the same exception with its original traceback. A secondary serialization
failure is recorded without masking that original exception. Successful return
identity and original numerical bits are preserved.

The focused raising-backend test includes NaN and negative-zero request bits,
asserts that clocks are already stopped when serialization starts, and checks
exception identity. A second focused check verifies that a serialization error
cannot replace the backend exception. The accepted Pi return-identity/failure
statistics test also passes. No successful historical numerical evidence was
rerun or altered to claim this path had been observed previously.

In EXT, raw adapter `solve_time` still includes its instrumented backend wrapper.
Use `preparation_cost.solver_invocation` for the exclusive backend clock; preserve
the original adapter/event fields as recorded. The joint solution-ready clock
subtracts measured evidence-only conversion/journal spans and includes B's two
required captures. Continuity binding is charged conservatively in full,
including its small in-memory diagnostic metadata construction. Actual clipping
is a later runtime phase, measured separately. Component spans can be nested;
they are not summed to synthesize a complete latency distribution.
