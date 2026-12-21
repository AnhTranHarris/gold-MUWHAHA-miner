# Native V14/V15 single source policy and teacher owner — 2026-12-20

Parent: cooperative event owner, commit `d3e7d8e6b77ccd4fbbf2d1f265bdcb0929b0e60f`, archive SHA256 `a2b27b075915d3c87a52b03405761371b5559a3134ab98bf82cd0379e71b4869`. Preserve that checkpoint and the R4 control.

## Structural redesign

- V14 and V15 native source connections own all original policy slots, parent occupancy, reservation IDs, and directional route rules per connection. The native routing functions are unchanged from the earlier exact-policy fusion. Frozen mode/family coefficients are copied once at startup and subsequent family changes are rejected.
- Remove production Python policy and teacher callbacks, duplicate per-decision dictionaries, copies of parent/decision arrays and vectorized single-record label assembly. The native teacher operates on the canonical source labels in the existing connection record. Native V14 tracks only compact parent arrivals that filled the third slot; V15 tracks chronological parent offer identities inside the still-needed pressure/branch window. Independent counterfactual branches and original outcome authorities are retained.
- Retire auxiliary witnesses once no pending authorized teacher and pressure window can need them. The existing canonical V14/V15 connected row retention and delayed teacher receipt contract, including V15's 125-second deadline, remain; the separate Triple Ledger two-minute cap is unchanged.
- Diagnostic mode executes both inherited and native policies and both teacher phases. Policy integers must match exactly; teacher floating-point values compare with 2e-7 absolute plus 3e-7 relative tolerance to accommodate float transcendental implementations, NaN matching required. Trading output bytes are independently compared, including settled actual/loss/profit records, protection, lifecycle, route and projection artifacts.
- No claim of 30,000 QPS, new strategy fitness, arbitrary-date deployment, full-population or blind walk-forward. Independent research-only branch. Preserve the baseline and promote only under verified timing and behavior.

## Rebuild

```bash
python lineage/source_heads/build_finite678.py PROTECTED_RUNTIME PRIVATE_STAGE
python lineage/native_v1415_owner/install.py PRIVATE_STAGE NEW_STAGE
cp NEW_STAGE/engine_aovl_native_retention.so candidate/engine_aovl_historical_independence.so
python seal_candidate.py
```

The checkpoint retains the prior cooperative source graph library. Read the top-level restore instructions and pinned requirements. Fresh work directory required. Use `--check` to invoke the reference policies and teachers; never report diagnostic QPS as normal execution. Receipt: `receipts/native_v1415_receipt.json`.

Remaining architecture: V5–V11 and R5 Python feature/inference orchestration remains, as do the 25,816 shared path scans seen in the 90k replay. Profile the uninstrumented native execution/receipt costs before redesigning the next owner. Retain V18/V19–V21 specialized adaptive authority but replace infinite influence with causally expiring sufficient statistics after separately verified behavioral redesign.
