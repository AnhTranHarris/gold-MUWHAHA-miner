# Chronological packet owner — 2026-12-24

Research candidate only. Parent rollback: 200a4aca40a141f3274d4e06b333ef0b4818f462. Full source checkpoint (including both native execution and mature-training artifacts): [Drive archive](https://drive.google.com/file/d/1kpPFVTm73-tsYVrJVwlvZx_fi3m0WjAN/view). SHA-256 d02f0bccc9c962cc97b48e70a0aaaaf6d9534da58fdf72d00f4d7c04f071579d; 27,200,298 bytes verified from Drive metadata. Apply the three patches in chronological order to the parent archive and rebuild using the included builder. The full archive contains 1,077 verified content pins.

- 900k exact 46/46, final 90k exact 60/60, training 91,519 packets exact, 1.8M archive aggregate parity exact. Peak ledger 1,162/1,200; 120s market time.
- Previous 1.8M RSS median increase 22.38 MiB; current -0.47 MiB, passes 16 MiB bounded observation gate. Offline mapping advice is not a permanent cure for underlying full-prefix timestamp lookups.
- Two sequential 90k timing pairs: 4086.2 → 3987.0 QPS (-2.43%); 3847.0 → 3386.3 QPS (-11.98%). No demonstrated throughput gain; research candidate not promoted. Current worker is unlike prior 19,093-QPS benchmark. 30k/300k goals not achieved.
- Full-pretraining source plane preserved, no fitting, no independent OOS or MT5/live qualification. Separate experimental chronological index and geometry overlap audit pass exact focused checks but are not wired into the engine.

See chronological_packet_owner_receipt.json for complete measured evidence and limitations. No raw history or model banks published in this branch; the sealed archive is in Drive.
