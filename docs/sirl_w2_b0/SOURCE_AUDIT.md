# Exact source inspection

Read from Git objects; no branch migration, V2 import, cache generation or source modification.

| Contract | Revision and exact source | SHA256 of complete source |
|---|---|---|
| `du_ref =` | [48adbdf6:src/apex/control/mpc/cost.py:53](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/48adbdf64d492592d15e23c917aca71fa58aa8a5/src/apex/control/mpc/cost.py#L53) | `1b8367af3a41c72fc24573a92d9dba526100e53985e33d2626084b1222c5623b` |
| `du_ref =` | [2d8697ed:src/apex/control/mpc/cost.py:53](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/2d8697ed5ccb0decc8ec02979328808ae48e1c74/src/apex/control/mpc/cost.py#L53) | `1b8367af3a41c72fc24573a92d9dba526100e53985e33d2626084b1222c5623b` |
| `ref["a_ref_mps2"]` | [48adbdf6:src/apex/control/mpc/preview.py:60](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/48adbdf64d492592d15e23c917aca71fa58aa8a5/src/apex/control/mpc/preview.py#L60) | `c3e74f7c197ed42961f3494b6be8061570d294d790214e2e27401a2771a418cf` |
| `ref["a_ref_mps2"]` | [2d8697ed:src/apex/control/mpc/preview.py:60](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/2d8697ed5ccb0decc8ec02979328808ae48e1c74/src/apex/control/mpc/preview.py#L60) | `9f16c3318576c0a15bc9a84a964c13696f201c83dd439cb5a09f0bd35b8e7c3d` |
| `correction = np.array` | [48adbdf6:src/apex/control/trajectory/tracker.py:92](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/48adbdf64d492592d15e23c917aca71fa58aa8a5/src/apex/control/trajectory/tracker.py#L92) | `ffa5d9968650c97411121ba3dedd89a5de04a1a9ce832c50efa351763567ef27` |
| `correction = np.array` | [2d8697ed:src/apex/control/trajectory/tracker.py:92](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/2d8697ed5ccb0decc8ec02979328808ae48e1c74/src/apex/control/trajectory/tracker.py#L92) | `ffa5d9968650c97411121ba3dedd89a5de04a1a9ce832c50efa351763567ef27` |
| `d.fx_total / p.mass` | [48adbdf6:src/apex/models/vehicle/dynamic_bicycle.py:249](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/48adbdf64d492592d15e23c917aca71fa58aa8a5/src/apex/models/vehicle/dynamic_bicycle.py#L249) | `c93b674924eed24f9641ebe263863b3422cba5eb1665c0d93dd6cd00bdfd462f` |
| `d.fx_total / p.mass` | [2d8697ed:src/apex/models/vehicle/dynamic_bicycle.py:251](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/2d8697ed5ccb0decc8ec02979328808ae48e1c74/src/apex/models/vehicle/dynamic_bicycle.py#L251) | `f98fb65312bab4594110eb0a950b0f045b5bea6d18cc081a57bce6978b90762d` |
| `Ambiguous acceleration semantics` | [48adbdf6:src/apex/planning_reference/reference.py:105](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/48adbdf64d492592d15e23c917aca71fa58aa8a5/src/apex/planning_reference/reference.py#L105) | `d147a6eb193b37e3c7773261d19550c1383528b7aad6f204818f432325b327e3` |
| `Ambiguous acceleration semantics` | [2d8697ed:src/apex/planning_reference/reference.py:105](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/2d8697ed5ccb0decc8ec02979328808ae48e1c74/src/apex/planning_reference/reference.py#L105) | `d147a6eb193b37e3c7773261d19550c1383528b7aad6f204818f432325b327e3` |
| `a = vxs * ds - r * vy` | [2d8697ed:src/apex/physics_v2/reference.py:177](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/2d8697ed5ccb0decc8ec02979328808ae48e1c74/src/apex/physics_v2/reference.py#L177) | `d6ce233bf857dd818b88e47d0cd67f179ed41983c319e0c9d8b37e4b9d01aee2` |
| `isinstance(reference, EnrichedReference)` | [2d8697ed:src/apex/physics_v2/composition.py:16](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/2d8697ed5ccb0decc8ec02979328808ae48e1c74/src/apex/physics_v2/composition.py#L16) | `ad2eaf249ff837bbc085b6e066c8db980bf00560b2d0a6abc943c1ff2679d360` |
| `d.fx_total / p.mass` | [2d8697ed:src/apex/physics_v2/plant.py:130](https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle/blob/2d8697ed5ccb0decc8ec02979328808ae48e1c74/src/apex/physics_v2/plant.py#L130) | `33bf2d8def2bb088b4e5f08029b85a2be85cb6f33181e1363b25598f4a91d50d` |

The complete cost and tracker files are byte-identical between the two revisions. The V2
preview adds nominal vy/r/steering and body-heading-aware progress; acceleration still occupies
preview row 10. V2 enrichment supplies `vx_s * s_dot - r * vy`; cache binding covers source,
model, vehicle, tire, configuration and interpolation. Its factory validates only references
that are instances of `EnrichedReference`; a generic wrapper passed directly to that factory
would evade that nominal-cache branch. The proposed adapter must explicitly validate and
compose the original parent first, then separately admit an uncertified advisory overlay.

For diagnosis replay, restore the original W2-A archive and its pinned runtime first; use a fresh
output directory. The runtime is reconstructed from the legacy Git revision, not the V2 checkout.
With the existing workspace environment:

```sh
VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -B docs/sirl_w2_b0/diagnose_retained.py \
  --output /private/tmp/sirl-b0-fresh-diagnosis
```

The script refuses output reuse and denies optimizer/controller/plant execution. It checks ledger
hashes and all 138 indexed W2-A artifacts before and after assessment. It never dispatches trials.
The recorded command used the default `results/sirl_w2_b0/final` destination and wrote `final.log`;
see the archive index. Proposed future backend tests and numerical protocols are unexecuted.
