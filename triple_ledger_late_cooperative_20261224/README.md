# Triple Ledger — late cooperative ownership, December 24 2026

**Research candidate, unpromoted.** Parent commit b0474e5fd61b086324f6fb98e76eafcac3d5e572; parent runtime archive SHA-256 afac28092cd454cb559e74d9fbe5424352c7a5d8f0e7b2f16ab470c4f5319eee.

Apply `late_cooperative_owner.patch` from the verified unpacked parent root using `git apply --check` followed by `git apply`. Rebuild from a fresh private stage using `lineage/late_cooperative_owner/build.sh`. The paired execution owner and frozen weight pack were byte-identical to the parent.

Verified complete runtime bundle: TL_LATE_COOPERATIVE_OWNER_20261224_FULL.zip
- 27,141,619 bytes
- SHA-256 8dc410b98e9c7dd9c9264296d58f830224c98c0c8e8d3a6bc81498f6c3709e63
- MD5 8c86c15047a7e6b2b9c4f5345134366d
- Drive metadata confirms both hashes and size. The protected inherited runtime and pinned dependencies are still required.
- Full evidence: receipts/late_cooperative_owner_receipt.json inside the bundle.

## Verified checkpoint
- Matched full-pretraining 900k: 17,708.75 → 19,092.69 end-to-end QPS (+7.82%). Previous checkpoint 18,319.82. All 46 checks exact.
- Matched instrumented 90k: 13,240.74 → 13,624.81 QPS; 60/60 exact. V17–V21 specialist time 1,027.51 → 930.31 ms. Training stream exactly matches all 91,519 packets from the parent, including checksums; no fitting.
- V17 source records 11,024 → 640 bytes, V18 5,560 → 328 bytes; 1,233,913,856 logical record-payload bytes avoided over 900k. V16 removes extra retention after counterfactual completion; preserves compact R99 basis and authorized finite counterfactual state.
- Register-resident exact projection oracle: 241,664 bit-identical coordinates. A shared split-transition directory experiment was slower and explicitly rejected.
- Sustained 1.8M: 18,768.60 QPS; peak ledger 1,162 of 1,200. 120-second ledger TTL unchanged. Total RSS increase 22.38 MiB exceeds 16 MiB criterion; sampled anonymous PSS +1.08 MiB, file-backed PSS +20.73 MiB. Investigate residual file mappings; no claim of complete memory plateau.
- 30,000 and 300,000 QPS gates remain unmet. Frozen economics negative; no fresh training, full-population run, MT5 qualification or independent walk-forward survivability. No promotion.
