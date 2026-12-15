# ASAP-S independent review and Verification

**VERIFIED_AWAITING_ACCEPTANCE** for the negative result at
`e1bcd1287b64c14086e648881674abab5bc76a6d`. Independent Engineering Review
passed after checking all 43 archived members, both protected tags, 467
bindings, the executable delta and all five supervisor receipts. Control
rejected packet 29 on heading. S1 and S2 rejected packet 30 on yaw rate.
The terminal diagnostic identifies each rejection separately from accepted
handoffs and the later in-flight packet.

Verification checked the archive SHA and every member, extracted a fresh
copy and reproduced [the readback](READBACK.json) byte for byte with
`audit_evidence.py`. The numerical identity, installed dependency hashes
and ABI matched. The 69 passing focused checks in [the manifest](EVIDENCE.json)
apply from `1f64a414ca91ebd1d6fe9168b52cd480d60930f8` through the
documentation-only delta. The request audit checks all bounds, the eight
recurring state and previous-input entries and evaluation with the full
recorded parameter vector. It does not independently regenerate preview
or terminal weights. The cumulative worker ledger closes at 2137.327892250 s.
All three failures stand. The successor investigation has separate authority.
