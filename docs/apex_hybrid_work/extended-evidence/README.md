# Extended Hybrid evidence

| Stage | Exact campaign index | Original event journal | Engineering figure |
| --- | --- | --- | --- |
| A matched | [A index](A-campaign.jsonl.gz) | [A events](A-extended-matched.jsonl.gz) | [A](A.png) |
| B front-stiffness mismatch / late work | [B index](B-campaign.jsonl.gz) | [B events](B-extended-mismatch.jsonl.gz) | [B](B.png) |
| C full lap | [C index](C-campaign.jsonl.gz) | [C events](C-full-lap.jsonl.gz) | [C](C.png) |

Gzip files contain the original JSONL bytes. The index records exact source, reference, backend versions, limits, plant and case lineage. Renderings use original states and selected native receipts from those journals. Gray in the track maps is the admitted geometric path. Colored lines show held authority, and light vertical lines on time traces show switch instants. Pending final actions and all expiry cancellations remain in the evidence. The plotting environment was separate from the simulation environment and did not execute controllers. Verify file identity with `shasum -a 256 -c SHA256SUMS` in this directory. [Results and interpretation](../EXTENDED_VERIFICATION.md)
