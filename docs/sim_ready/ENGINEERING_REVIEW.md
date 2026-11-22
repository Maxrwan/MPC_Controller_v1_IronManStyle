# Independent Engineering Review

**ENGINEERING_REVIEW_PASS** for `4fe3a45e1138f4a5b5a0a26186f9e33e82a4bf04`.
Reviewer: independent agent `/root/sim_ready_review`, separate from implementation.
This is the one focused review requested by Primary, including correction checks.

Initial candidate `a903855a419a1df0829e5a3e50f8109f7045611f` required two corrections:

1. Missing/incomplete/off-grid gains could reach ACCEPTED authority before a later tracker
   failure. Corrected completion rejects before insertion and preserves old valid authority.
2. Startup's moving application clamp retained the initial seed rather than original
   `startup.controls[0]` preposition. Corrected prelaunch check/report consumes the exact
   accepted startup pair and caller-observed preposition duration before moving commands.

The reviewer independently reproduced both on the initial candidate and confirmed the fixes
using no-solve scripted checks on the corrected revision. Startup nominal and first checked
input matched; a replacement without gains was rejected while old authority remained usable.
No optimizer construction, solve or plant motion occurred during review.

Review also covered held-feedback identity/time lookup, restoration of actual applied context,
deferred preparation authority, reset/cleanup, exact source-export trust anchor, runtime target
separation and original urgent-demand exposure. The only modified preexisting repository
paths are `docs/CODEX_HANDOFF.md` and `docs/DECISIONS.md`. Scientific and W1 implementation
files are unchanged. **No remaining actionable findings** in this Control-owned software scope.

The reported94-test WORK result was not rerun by the reviewer. Subsequent authorized focused
Verification freshly passed94 tests on the same exact implementation and ran the Linux native/
scripted interface admission. [Machine evidence](verification.json) separates these populations.

This review does not establish genuine Linux NMPC optimization, an external closed loop,
moving-start approval, Planning/Safety clearance, physical safety or real-time feasibility.
