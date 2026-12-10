# Local final-readiness resource proposal

The pinned launcher requires8 GiB free space before any local worker dispatch
(`experiments/a1_ext/cli.py::dispatch`). Current observed free space is about6.4 GiB.
No numerical worker or test has been dispatched for this assignment.

Proposed resource-only amendment: lower only this assignment's local pre-dispatch
reservation to4 GiB. Keep the1 GiB monitored floor, all output/wall/source/thread
guards and future Pi8 GiB reservation unchanged. No historical evidence deletion.

Prospective final-readiness suballocation, within the existing unused balances:

- Up to90 s total shared software/review/verification/analysis/export wall time,
  charged to the remaining96.777 s EXT shared allowance and154.113 s inherited
  shared allowance. Reuse applicable tests; no E/F/G reruns.
- One optional JIT capability/parity worker, at most90 s including cleanup,
  one compiled solver construction and at most two retained contexts, one ordinary
  and one demanding. At most four solves (ordinary C and C-JIT at each context),
  no physical evolution or broad closed-loop experiment. Compiler failure or
  timeout ends the optional branch without rescue iterations.
- At most32 MiB new local raw/temp compiler evidence, within the existing64 MiB
  EXT raw cap (previous raw23,946,746 bytes), and the existing128 MiB total EXT
  allocation. Source/archive/Git duplication remains within the reserved bound.

The inherited shared total starts at1045.887119/1200 s; total starts at
2203.488904/5700 s. This proposal neither resets nor enlarges those ceilings.
Independent source review and read-only research can continue while this resource
disposition is pending. No relaxed mathematical or scientific acceptance limits.
