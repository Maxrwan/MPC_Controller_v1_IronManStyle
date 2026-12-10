# C-JIT — deferred, not numerically verified or selected

The optional source-pinned attempt at `c5fc7dadb3cb3abf990a971c262a91d9a01d7cec`
reached CasADi3.8.1's supported IPOPT JIT code-generation path on macOS ARM64.
The existing88-decision C NLP was passed unchanged to IPOPT with `jit=true`,
`compiler=shell` and `jit_options`; objective, dynamics/RK4, bounds/constraints,
tolerances and warm-start settings were untouched. These options are documented
by [CasADi](https://web.casadi.org/api/html/d4/d89/group__nlpsol.html) and its
[maintainer JIT example](https://github.com/casadi/casadi/wiki/FAQ:-how-to-perform-jit-for-function-evaluations-of-my-optimization-problem%3F).

The pinned wheel includes the shell importer; Apple clang17 was available.
The generated C source was about6.2 MiB. The one compile invocation used
`-O2 -fno-fast-math -ffp-contract=off -fPIC -c`, without unsafe math or reduced
precision. It reached the predefined35 s compiler deadline (35.015533 s), was
killed/reaped, and CasADi initialization reported compilation failure. Total
JIT initialization before that disposition was36.570054 s; whole guarded worker
including both base-model constructions/setup was51.661931 s. No optimizer
solve or plant evolution occurred, so numerical parity, solver admission,
recurring JIT latency and target viability are **unavailable**.

The compiler adapter preserves source, command, flags, receipts, log and partial
object files; it monitors parent-worker liveness and kills its compiler process
group on failure/timeout. Original negative evidence is retained under
`final_jit01`. No timeout extension, compiler flag sweep, graph expansion,
reformulation or second attempt was made. A generic unavailable optional path
does not prevent A/B/C; the final Pi manifest excludes C-JIT explicitly.

The experimental plumbing has focused software coverage and receives its own
source/evidence review. This does not establish mathematical/numerical JIT
parity. The bounded investigation stops here under Primary's fallback instruction.
It does not prove that longer compilation or a different future implementation
would fail, and it makes no performance claim against JIT in general.

For ARM64, the exact pinned CasADi3.8.1 Linux wheel exists for Python3.11 ABI3
(including Python3.12), and its SHA is already in the dependency lock:
`dd7c359faa65c1ab77e3ddfe179fa725ff28f4c9f9b1c90a95e7a7bb3495be5d`.
[Pinned distribution](https://pypi.org/project/casadi/3.8.1/).
Native JIT would additionally require a target C compiler/linker and standard
development headers (normally GCC/build-essential on Debian, or Clang). Their
presence and successful compilation on the actual Pi have not been tested.
They are not required for the selected A/B/C wheel-based benchmark. No Mac
compiled artifact is suitable for transfer as a Linux ARM64 library.
