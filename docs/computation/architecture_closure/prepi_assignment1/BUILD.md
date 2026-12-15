# Assignment 1 native build decision

Use one strict-floating-point O1 compilation of the unchanged reserve translation
unit, with -fno-fast-math and -ffp-contract=off. CasADi generates the linked,
serialized IPOPT backend through its existing shell interface. Compare generated
C against normalized SHA-256
71e2ef5a93ee9844e5a116c78c7792a58d2825b7208c7f92a6d59a59f7c820c0 after replacing
only the temporary CasADi prefix. The timing adjustment remains numerical per
request, including while raw and restored vectors are checked against the NLP.

The historical reserve translation unit was 12,893,245 bytes. Its Hessian and
Jacobian generated functions were 3.68 MB and 2.32 MB, versus 0.59 MB and
0.53 MB in the shared graph. The generated repeated RK4 derivatives added
substantial common work in both. Both monolithic O2 attempts exhausted their
earlier limits. The 870 s attempt still showed about 826 s of sampled compiler
CPU near the deadline. O1 avoids changing the graph or introducing a multi-file
artifact contract. Recurring performance and numerical parity remain empirical.

The single build-only budget is 5,400 s from compiler entry with a 5,520 s
worker allowance. Linking shares the compiler watchdog. The worker gets a
private process group and an independent process-tree supervisor. On the Mac,
monitor Foundation thermal pressure, AC power and battery, published CPU caps,
compiler process CPU and resident memory, and free storage. Serious or critical
thermal pressure or loss of AC is an immediate stop. A published sustained CPU
cap is a stop after 15 s. The monitor fails closed on a missing required hardware
report, loss of process observability, 1 GiB available memory or disk floor,
a process tree over half physical memory, or a bounded output failure. Startup
reserves 4 GiB. Two compiler-blocked fresh-process load and parity checks are
required before disturbance dispatch.

The historical numerical ledger and failed compile artifacts remain preserved.
This standalone build ledger charges installation separately.
