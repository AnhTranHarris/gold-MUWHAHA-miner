# Triple Ledger paired learning, December 24 2026

**Research candidate, unpromoted.** Parent Git commit 0e77de4ba6e25b3e6b8703b3f9cca6b305c10772. Parent runtime archive SHA-256 370d7e81ac49b8e1278990ad1d02b28d4917a1fab85e62d177fa70e475247d3c.

Apply both patches sequentially from the unpacked, hash-pinned parent bundle root:
```sh
git apply --check /path/to/paired_learning_owner.patch
git apply /path/to/paired_learning_owner.patch
git apply --check /path/to/context_build_guard.patch
git apply /path/to/context_build_guard.patch
```
See lineage/paired_learning_owner/README.md. The second patch is mandatory: the initial rebuild unintentionally reintroduced an inherited 83-slot global exchange; the final build restores compiler-resolved direct context ownership and fails closed if the optimization is absent. Neither patch should be deployed alone.

Verified full runtime bundle: TL_COOPERATIVE_PAIRED_LEARNING_OWNER_20261224_FULL.zip
- 27,121,870 bytes
- SHA-256 afac28092cd454cb559e74d9fbe5424352c7a5d8f0e7b2f16ab470c4f5319eee
- MD5 b32e82e9db2302314998bfb89823e1e7
- Protected inherited runtime and pinned dependencies are still required.
- Full receipt: receipts/paired_learning_owner_receipt.json, within full archive.

## Whole-engine checks
- 900k matched full-development replay: parent 16,384.49 QPS; final 18,319.82 QPS (+11.81%). 46/46 exact operations/receipts. 90k profiled replay: 11,160.04 to 12,799.76 (+14.69%), 60/60 exact.
- 87,308 duplicate Framework publications; 899,999 repeated expiry operations; 715 duplicate H7 market anchor builds; 63,485 repeated path updates eliminated. R08 historical diagnostic record retention zero.
- Independent learner oracle: 91,167,168 exact numeric member comparisons, forced fork exact, synthetic divergence 814,720 member checks, 133,488 H7 cases with zero mismatches.
- External causal training stream matched all 91,519 packets; no fitting or retained training rows.
- 120 s market-clock ledger, 1,200 raw quote cap, 550 normal benchmark. Final 900k peak 1,050 quotes, transitional 1.8M peak 1,162. Final run passed limited RSS slope gate, not proof of indefinite plateau.
- Three ledger roles and independent directional/economic authority retained. No frozen model weights or specialist decision rules replaced. The inherited 122/125-second specialist evidence allowances are distinct from the trade ledger and remain subject to future review.

30,000 and 300,000 QPS gates not met. Real MT5 qualification, accuracy/profit training, full population and out-of-sample survivability remain outstanding. No claims of profitable trading.
