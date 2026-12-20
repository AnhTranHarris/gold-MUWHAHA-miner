# Triple Ledger runtime restoration, September research harness
This checkpoint contains the compiled historical-independence candidate, single native execution owner, native source graph, all callback libraries, original frozen directional/HFT/protection banks, source generators and a relocation/preflight runner. It does **not** contain the original 3.4 GB inherited runtime or tick tapes. Attach the protected original tree and its sibling raw tape and results directories. Never use the package as a live MT5 EA. No training or production promotion.

Tested on Linux x86_64 CPython 3.12 with the versions in manifest.json. Install missing dependencies into an isolated overlay or environment, e.g. in the previously validated base environment:
```bash
python -m pip install --target ./deps -r requirements-runtime.txt
python -m pip install --target ./deps --no-deps --index-url https://download.pytorch.org/whl/cpu 'torch==2.16.0+cpu'
export PYTHONPATH="$PWD/deps"
python restore_and_run.py --runtime /path/to/triple_ledger_cumulative --work /path/to/fresh-run --n 90000 --chunk 317
```
Run with --verify-only for a preflight and use a different fresh work directory for replay. The complete manifest requires exact bytes. The new catalog bootstrap binds the authenticated catalog before quote-zero probe calculation, activates the catalog during bootstrapping, and accepts only an identical repeated binding before the first received execution. No calendar fallback is restored.

The recipient is currently September-only: the frozen four-month directional snapshot is eligible from September, and the native driver uses September HFT/protection models and tape. A full nine-month walk-forward run needs month-specific causally authorized bundles, not this one reused before its availability. The economic regression harness starts at $500, not $100,000. The engineering result is not evidence of profitable trading or promotion.
