# WU30 — independently reconstructed received inference storage
Parent WU29 source commit: 38b2e1ee3da565ba830af25769c24d153e89c3aa.
Opt-in engineering candidate, not a new trading policy. WU27–29 recovery and the complete connected runtime remain involved. No model fit, threshold change, or historical trade lookup is introduced.

- Native legacy AOVL frame, probe/event, V9–V11/union matrix, V6–V8 persistent delta, V12–V21 source indexes and matured records, V19 gaps, maturation witness cache and three reciprocal lane indexes independently decode and swap into a matched live frontier. The V11 quote clock borrows the already received tape rather than copying it.
- Python V12–V21 specialist owner records, caches, active row identity, separate BUY and SELL buffers and native V13/V18 owners are reconstructed. 22 V13 stream routers, ten V18 cohort handles and one probe are newly allocated at each checkpoint. Frozen models and callbacks are still attached from the existing runtime.
- Binary gzip serialization is streamed, with bounded wire checks, SHA-256 and canonical reconstruction. Raw quote tape is excluded. Verification rejects stale and truncated native storage before replacing state.
- May received-tick fixture: 10,000 quotes, 97 offers, 31 executions, 30 settlements, one open position. Two natural open-position boundaries at 5075 and 7874; 33 native Python handles at both. All 17 native arrays, settled trade journal and guard trace equal WU29 exactly. Prior recovery proofs repeated.
- This is matched-frontier owner reconstruction, not a full runtime process restart. It does not prove broker reconciliation or actual market-triggered protection-shadow restoration. The checkpoint serializes existing non-ledger owner histories; it does not enlarge the three ledgers' 120-second windows. The native recovery payload and owner histories must not be interpreted as a new operational ledger or proof of bounded full-population memory.

Build and reproduce from the existing WU29 attachment:
```sh
python work/lifecycle_population/warm_lifecycle/build_storage_state.py
python work/lifecycle_population/warm_lifecycle/build_specialist_owners.py
TL_COMPONENT_AT=5075 TL_LIFECYCLE_AT=5075,7874 bash recovery/run_wu30_storage_candidate.sh --received-tape "$PWD/recovery/wu26_received_may10k.bin" --engineering-prefix 10000 --out "$PWD/work/lifecycle_population/warm_lifecycle/wu30_may10k"
```
Existing May fixture from Coinexx source month05.bin at ordinal 4440198; SHA256 e3f92dcdcf6c46938cb17076e6e67c9194ca7eeea864e2608690e8ebbd29cad0. No new raw quote file.
