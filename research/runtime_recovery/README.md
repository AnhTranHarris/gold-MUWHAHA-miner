# Triple Ledger finite causal adaptation / fused V13 checkpoint

This archive extends the prior authenticated V5–V15 shared native redesign. It contains the rebuilt native source, bounded specialist records, exactness receipts, protected input hashes and an isolated restoration entrypoint. The original 71,794,750-quote population, inherited model artifacts and pinned Python dependencies remain external.

Read lineage/finite_adaptation/README.md and receipts/finite_adaptation_receipt.json before running. This checkpoint replaces the inherited infinite-tail R62/V13 adaptation with a strict one-hour source-age horizon and fuses the 20 fixed V13 teacher-identity stores without changing their independent decision authorities. Previous bounded-memory receipts remain as historical lineage.

Linux x86_64 CPython 3.12 with the pinned dependencies:
```bash
python -m pip install --target ./deps -r requirements-runtime.txt
python -m pip install --target ./deps --no-deps --index-url https://download.pytorch.org/whl/cpu 'torch==2.16.0+cpu'
export PYTHONPATH="$PWD/deps"
python restore_and_run.py --runtime /path/to/triple_ledger_cumulative --work /path/to/fresh-run --tape /path/to/authentic_quotes.bin --offset 0 --n 90000 --chunk 997 --check
```

The default tape remains the authenticated September research slice, offset 5015135. The only complete available execution family is ID 9, eligible from 2026-09-01 UTC under the inherited research convention. Do not fabricate a missing model or activate it before its causally authorized date. This is not a profitable or live-qualified system; fitness, full population testing, forward survivability and MT5 packaging are unfinished.
