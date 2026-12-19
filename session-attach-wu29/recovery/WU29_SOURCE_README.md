# WU29 — portable received inference recovery
Parent WU28 source commit: aff6d8f5596da1df20c8fbbbb71b7775cc86aa9f.
Opt-in protected engineering build; no changes to trade decision rules or frozen model authority.

- V12–V21: independent native inference clocks, active pending packet records, admission slots, window and hazard statistics, outstanding V19 anchors, V20 prefix rings and trials, V21 pending source index mapping. Older AOVL pending memberships and publication counters stay connected.
- R99/R61 Python received specialist state, active V12/V16 source records, separate V16 slot arrays, counters. Explicit little-endian array/float encoding preserves exact bits and read-only flags. No pickle, model execution during load, training, quote tape or callback pointers in the payload.
- Recovery is bound to a matching live native frontier. Matured record history, frozen assets, quote views, historical frame/probe/matrix spools, Python derived caches and other component owners stay connected. These are not reconstructed by the new API. Full independent runtime/broker restart is not yet qualified.
- Two populated committed checkpoints at 5075 and 7874 on the original 10,000 received May quotes. Both decode independently and rehydrate in the running engine. All 17 native outputs, settled journal and guard trace exactly match the WU28 control. WU27 independent ledger continuation repeated successfully. WU28 synthetic codec fixture exercises nonempty exit/cliff/protection contracts and invalid-index rejection; actual policy-triggered shadow restoration still needs genuine market evidence.

Build:
```sh
python work/lifecycle_population/warm_lifecycle/build_inference_state.py
TL_COMPONENT_AT=5075 TL_LIFECYCLE_AT=5075,7874 bash recovery/run_wu29_inference_candidate.sh --received-tape "$PWD/recovery/wu26_received_may10k.bin" --engineering-prefix 10000 --out "$PWD/work/lifecycle_population/warm_lifecycle/wu29_may10k"
```
May fixture from the existing Coinexx source month05.bin at ordinal 4440198, 10000 packed 16-byte quotes. SHA256 e3f92dcdcf6c46938cb17076e6e67c9194ca7eeea864e2608690e8ebbd29cad0. No raw quote duplication.
