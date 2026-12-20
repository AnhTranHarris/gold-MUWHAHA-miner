# Triple Ledger V5–V15 shared computation and native policy redesign checkpoint
This archive extends the authenticated native runtime recovery checkpoint. It contains native libraries, source code, immutable execution manifest, exactness receipts and restoration entrypoint; the original large inherited runtime, original large quote tapes, and dependency packages remain external.

See lineage/v5_v15_fusion/README.md, receipts/v5_v15_grade90k.json and receipts/v5_v15_alternate_grade.json. The prior causal execution checkpoint is retained. Use --check for per-expression audit mode.

Run in Linux x86_64 CPython 3.12 with the pinned dependencies:
```bash
python -m pip install --target ./deps -r requirements-runtime.txt
python -m pip install --target ./deps --no-deps --index-url https://download.pytorch.org/whl/cpu 'torch==2.16.0+cpu'
export PYTHONPATH="$PWD/deps"
python restore_and_run.py --runtime /path/to/triple_ledger_cumulative --work /path/to/fresh-run --tape /path/to/authentic_quotes.bin --offset 0 --n 90000 --chunk 997
```
Without --tape the default is the protected September research slice at offset 5015135. The only available complete execution family is ID 9, eligible from 2026-09-01 UTC under the inherited research-eligibility convention. Earlier complete banks and later broker calendars are not fabricated. Hash validation is required; invalid input fails closed. Do not use for live trading or training. The candidate matches 23 protected artifacts plus both projection arrays, but does not improve the protected sample's losing economic outcome. Full-population and walk-forward survivability are unproven.
