# Native cooperative inference dispatch (engineering candidates)

Accepted parent: 66e453a1956872c28f05e9d72baf4850cec20d17.
Previous native-deadline/geometry experiment remains separate and unpromoted.
This overlay is implemented on the accepted parent, with all existing native
and Python source intelligence preserved. No model thresholds, coefficients,
BUY/SELL logic, entry authority, quote transport, rolling120 availability,
adaptive update ordering or native lifecycle exits have been changed.

## What changes
- `stack`: native CPython/NumPy C API packing for exact, aligned native-endian
  ndarray one-row numeric input. NumPy resolves mixed dtypes and performs
  casting. memcpy copies the exact bytes; unsupported calls execute original
  NumPy. No retained raw market rows, no altered quote availability.
- `bank`: persistent capsules own the official LightGBM single-row FastConfig
  objects on the previous pinned frozen-source R1/R2/R3/V5/V7 head groups. The
  original library evaluates every head in established order. No Python
  per-head stack, no memo of historical feature inputs. Independent V7 sides
  / narrow and broad models retain separate banks. Identity change invalidates
  the bank, unsupported inputs take original interface. Group adapters are
  from the pinned Speed11 file; new implementation replaces only Group.
- `both`: above exact paths combined. All other specialists remain connected.
- `deep`: additionally small multirow / strided exact-array packing plus a
  native finite real scalar-bound clip kernel; nonfinite, unsupported dtypes,
  keyword/output arrays and other calls use original NumPy. This is a
  separate candidate so a localized optimization never silently changes the
  established default. `deep_stack` isolates this packing/clip path without
  native LightGBM groups.
- The NumPy entry point hooks exist only within the isolated candidate process
  after inherited runtime setup. The parent files and entrypoints are untouched.
  Causal adaptation and the original runtime fit flags are untouched.

## Reproduce
Use the recovered cumulative runtime, pinned dependencies, source and tape.
No raw tick dataset is duplicated in this directory.
```sh
cd work/lifecycle_population
python native_dispatch/build.py
python native_dispatch/test_stack.py
python native_dispatch/test_deep.py
python native_dispatch/test_banks.py
python native_dispatch/test_bundles.py
TL_DISPATCH_STAGE=both TL_DISPATCH_PARITY=1 TL_SOURCE_TRACE=1 \
  bash native_dispatch/launch.sh january "$PWD/native_dispatch/parity30k" --prefix 30000
TL_DISPATCH_STAGE=deep TL_DISPATCH_PARITY=1 TL_SOURCE_TRACE=1 \
  bash native_dispatch/launch.sh january "$PWD/native_dispatch/deep_parity30k" --prefix 30000
bash coop_compute/launch.sh january "$PWD/native_dispatch/parent100k" --prefix 100000
TL_DISPATCH_STAGE=both bash native_dispatch/launch.sh january "$PWD/native_dispatch/both100k" --prefix 100000
TL_DISPATCH_STAGE=stack bash native_dispatch/launch.sh january "$PWD/native_dispatch/stack100k" --prefix 100000
TL_DISPATCH_STAGE=deep bash native_dispatch/launch.sh january "$PWD/native_dispatch/deep100k" --prefix 100000
python native_dispatch/qualify.py
```
Run each in fresh output paths. Source traces hash all observed callbacks;
timed parity instrumentation is not a speed benchmark. Exact output checks
compare all receipt fields except elapsed and new counters and all trade CSV
bytes. Kernel fixtures compare dtype, shape and exact bytes; synthetic tests
are not market replay. Frozen bundle fixtures use captured features from
January with nine model bundles, not those months' account simulations.
Full chronological January–September and actual MT5 forward evaluation remain
separate from engineering qualification. Candidates promote only upon
reproducible throughput improvement and exact behavior; no hidden substitution
into accepted launcher.

## Qualification disposition
Two uninstrumented same-host 100,000-quote deep/reference pairs returned
identical trade CSV bytes and stable decision/learning receipts.
The deep candidate is therefore the preferred **optional January engineering**
runner for the next wider qualification, not a replacement for the accepted
reference or a deployment guarantee. Both observed gains were positive but
modest: approximately 1.84% and 5.50%, pooled throughput 3.63% higher.
Use `TL_DISPATCH_STAGE=deep` explicitly; keep the reference launcher intact
and do not infer performance over different months from these prefixes.
Native head groups and pack/clip paths were tested byte-for-byte in the
traced 30k replay, including original exact callback digests. The stack-only
experiment was slower, so isolated kernel improvements do not constitute
promotion criteria. The native extension does not implement every Python
specialist as C++; unconverted and unsupported paths continue original
inference. It is not a finished MT5 EA or evidence of live profitability.
The final isolated bank-only timing was slower than its matched reference
(approximately -10.85%); do not promote it independently. Standalone actual
frozen head-bank fixtures also passed. The combined deep candidate has the
strongest repeated evidence, despite small overall gains and local kernels
being much faster. No claim is made that the isolated timing establishes
causation across host-load variability.
