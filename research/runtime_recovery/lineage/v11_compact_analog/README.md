# V11 / R46 compact causal analog representation and shared native static owner — 2026-12-20

Parent: protected native V14/V15 source-owner checkpoint, Git `e4ff9dd22a06833331cf330e6199d826dcb1b7b0`, Drive archive SHA256 `91402f13e65400e0c1b0970f604fed5774108536188eef4a4b4361352e285fbc`.

## Inherited architecture and redesign

The original R46 queried 896 historical trajectory templates per balanced/broad mode bank. Each independent RBF kernel query normalized four evidence categories separately: native both-side outcome estimates (six values), actual selected BUY (three), actual selected SELL (three), and positive-only perfect direction (two). It fed R46, R47 disagreement and consensus, R48 reallocation and R49 adaptation. The parent family-9 direct R46 flip thresholds are all +inf, but the downstream contributions are active and must not be discarded.

Replace each archive with a separately trained 136 -> 96 -> 48 -> 14 compact nonlinear specialist and linear residual. Each output has separate weights and standardized loss; an additional original directional-composite loss protects the R46 opinion. Separate selected BUY/SELL, native probabilities, transformed economics, tails and perfect direction remain explicit. Enforce valid probability/tail relationships. Nothing fits during execution. Normal inference loads only learned coefficients. No historical exemplars or raw reference banks are loaded in normal inference, and there is no fallback to raw history. Audit mode deliberately loads the authenticated original teacher for comparisons. The old protected family model remains externally pinned; its nonanalog V11 coefficients and thresholds are unchanged. Family 9 is the only complete connected authorized family; unavailable families reject. Student training has no new date, clock, authority or ledger permissions.

Second redesign: the native source static owner shares one received basis/trajectory/hash packet across balanced/broad and produces the two 160-coordinate specialist score packets together. All RidgeBook native/actual/perfect heads, Grammar, analog, Meta, disagreement, consensus, R48 win/cash and R49 adaptive input coordinates remain separate. No named policy/threshold or protected V14/V15 change. Original exact coordinate/hash functions generate the initial packet; one native coefficient-owner callback handles all static scoring. Diagnostic reference comparison uses 3e-6 absolute/relative float tolerance and exact direction fields.

## Offline training, without look-ahead

- `collect_prior.py` obtains 100,000 authentic prefix-only geometry queries from original January–August tapes (Jan–Jul 12,000/month; Aug 16,000). Eight finite V11 clocks require at most the relevant 180-second/1,024-quote witness; no future quote or trade label accessed. Only the inherited authorized family-9 teacher supplies training targets. Prior geometry query/tape/scanner hashes in `prior_geometry_receipt.json`; the 31 MB offline geometry cache is not shipped or loaded by runtime.
- `train.py` fits two independent compact coefficient banks using 84,000 genuine Jan–Jul queries, earlier bank coordinates and prior-only synthetic perturbations. August geometry is held out for early stopping. One earlier synthetic-only student was rejected on prior-only fidelity and never used for replay/activation. All prior sources predating the 2026-09-01 family authorization; no September replay query or outcome used to fit or select student weights. No teacher-training data relabeled with later market returns. The original teacher learned on pre-Sep data; the distillation is an approximation, not a new independently proven profitable model.
- Native inference paired microbenchmark and NumPy parity in `native_validation.json`; measured isolated test not overall QPS. Run receipts explicitly distinguish normal replay from slower diagnostic.
- No claim of exact raw teacher fidelity. Especially weak directional opinions can differ; strong-direction fidelity and downstream advisory changes are measured. Actual protected execution outputs are compared separately. These replay windows are development diagnostics, not untouched forward evaluation.

## Reproduce

Use protected inputs and pinned environment in root README. Build isolated native library and reproduce offline prior geometry and coefficients, if necessary:
```bash
g++ -O3 -ffp-contract=off -std=c++17 -Wall -Wextra -Werror -shared -fPIC lineage/v11_compact_analog/compact.cpp -o lineage/v11_compact_analog/compact.so
OPENBLAS_NUM_THREADS=1 python lineage/v11_compact_analog/collect_prior.py PROTECTED_RUNTIME candidate/v11_scan_view.so /fresh/prior_geometry.npz
OPENBLAS_NUM_THREADS=1 python lineage/v11_compact_analog/train.py PROTECTED_RUNTIME /fresh/student /fresh/prior_geometry.npz
```
Training is offline and explicit only; never overwrite a sealed candidate with unvalidated coefficients. Restore applies a hash-checked narrow source patch only to the private copied runtime. `--check` uses original teacher, compares the 1201-coordinate static packet and all retained V14/V15 QC; normal path eliminates historical analog recall. `receipts/v11_compact_analog_receipt.json` records full connected timings, results and byte comparisons. Prior lineage checkpoints preserved.

Curve fitting to these historically researched replay windows is not walk-forward survivability. This is a research checkpoint; no MT5 package, profitable fitness or 30k QPS qualification.
