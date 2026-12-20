# V5–V11 structural source-event redesign

Protected parent: 0bbc85701cfdcc120262b5dfcc801ac767d799ad (finite R62/V13).
This checkpoint is a **structural** candidate: exact expected outputs, not
an adaptive policy fit. Use it as the rollback target for the subsequent V5
finite-horizon behavioral candidate.

- The native source owner transports previously issued V5 probabilities (19 plus
  group) and V5 local predictors (four plus group). The maturity payload shrinks
  from 240 to 25 doubles; eliminate feature reconstruction and local cache
  of raw-byte identity keys. The original maturity and validity checks remain.
- V5 sequence and authority bases use native packing; one exact pure basis
  shared across V5, local economic, and V6. Prepack immutable expert and threshold
  coordinates. Local prediction evaluates the actual assigned cluster, not
  the other 31 empty matrix products. Independent heads and 32 clusters retained.
- V6–V8 feature transport uses native explicit coordinate packs, preserves
  distinct trained authority, two sides, structural experts and all thresholds.
  V6 shares the already normalized coordinates with the cluster head.
- V9 was already native (graph9 and finite9), so remains unchanged.
- V10 shared basis packs and actual, virtual and rank projections eliminate
  redundant matmuls. Keep separate full-native and sliced-native projections
  because BLAS reduction contracts differ.
- V11 shares query norm across two independent analog libraries; neither
  library's trained exemplars or labels are merged. Native exact normalization.
- Original NumPy nonlinear and BLAS computation retained where necessary
  for bit equality. No universal specialist or approximation.
- The structural-only checkpoint keeps V5 old count decay and bounded undo,
  but no V5 historical feature replay or byte-key cache. The next finite
  checkpoint separately changes this policy. V6–V8 adaptive tails, inherited
  Frame/Probe spools, Python orchestration and model availability remain.

Build the owner in a private staging directory with
`python build_owner.py /protected/runtime /fresh/stage`. Copy its native binary
only after verification. Compile packet.so with
`g++ -std=c++17 -O3 -ffp-contract=off -shared -fPIC packet.cpp -o packet.so`.
The manifest pins matching binaries and callback ABI; never mix them with
old teacher transport. See receipts/source_heads_structural_receipt.json.
