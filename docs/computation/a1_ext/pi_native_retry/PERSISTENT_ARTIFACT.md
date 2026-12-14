# Persistent compiled NMPC for Milestone 1

Build once at installation, using the reviewed C-JIT flags and an identified
Linux ARM64 target environment. The accepted Mac readback loaded the linked
evaluation oracles and matched the retained symbolic evaluation. The target
operator's reported 430 s compiler completion supports feasibility of a
longer setup budget. Neither observation demonstrates that a fresh Pi
controller can load a whole solver backend and reproduce its behavior.

## Recommended mechanism

CasADi represents an IPOPT `nlpsol` as a serializable `Function`. The
implementation and upstream tests exercise source, link and embed JIT
serialization with IPOPT. Source stores the original functions and may
recompile on load. Link binds the generated library path. Embed carries the
binary and has library extraction and existing-file behavior, so it is less
transparent for this installation workflow. The simplest next qualification is
`jit_serialize="link"` with `Function.save` at installation and `Function.load`
from a fresh process, at a stable installation-managed library path. This
reuses solver construction and compiled oracle linkage. It still creates
process-local IPOPT state. Warm-start history, online decisions, tracker and
authority are initialized normally at runtime. [CasADi serialization implementation](https://web.casadi.org/api/internal/d7/db4/function__internal_8cpp_source.html), [CasADi upstream IPOPT serialization tests](https://github.com/casadi/casadi/blob/main/test/python/function.py).

The supported `external(name, library)` route can load individual generated
oracles and is appropriate for offline parity. A set of loadable symbols
alone leaves IPOPT wiring unresolved. An operational adapter would have to
demonstrate that the exact callbacks used by IPOPT, including the Hessian,
really invoke the loaded code and preserve sparsity, output dimensions and
numerical behavior. Prefer the linked whole-`Function` route over building
a new adapter. [CasADi generated code and external functions](https://web.casadi.org/docs/#generating-c-code).

## Installation identity and invalidation

- Produce a small manifest with exact source revision, serialized graph SHA-256,
  generated C and shared-library hashes, serialized solver file hash, CasADi
  build, IPOPT and linear-algebra plugin versions, compiler/linker identities
  and flags, OS ABI/libc, architecture, floating-point format and dependency
  closure. Record input/output signatures and sparsities and bind any separately
  supplied constraint and variable bounds.
- Reject artifacts if the fixed graph changes. Examples include vehicle or
  tire constants, horizon, NMPC time step or RK4 integration settings, an
  objective weight baked into expressions, constraint structure or state/input
  layout. A solver option, plugin, compiler ABI, architecture or dependency
  change requires requalification of the deployed bundle. Changes to TVLQR
  and scheduling require their own acceptance even when the NMPC graph is
  identical.
- The agreed request boundary updates the six-state initial condition,
  previous applied input, preview arrays, terminal matrix and warm-start
  guesses. Their values are supplied through IPOPT inputs and the packed
  parameter vector. They do not change the compiled graph when dimensions,
  semantics and checked bounds are held fixed. The two validated renewal
  periods share an NMPC graph when the prediction grid and other definitions
  are fixed.

## Startup qualification

Load from a trusted, read-only installed location after checking all bytes
and the target ABI. Verify in two distinct fresh Pi processes with compiler
invocation blocked. Check the loaded linked path and symbol set, all five
symbolic-oracle parities and representative matched solver results through
the original optimizer admission and gain construction. Publish cold load
and first solve separately and retain any failures. A missing, corrupt or
incompatible artifact should produce an explicit blocked startup. Any
symbolic fallback requires an independently approved, timing-qualified
installation profile. The runtime should never compile as a recovery action.

This is a static recommendation. The retry compiles once under its own
contract and does not qualify across-startup artifact reuse.
