# Triple Ledger WU42 — shared causal source inputs

Parent: exact WU40 candidate `113568bf6ebb19f0a62be8bf5ead1215c27f22f4`. WU41 deadline traversal is a separate rejected experiment; it is not the WU42 parent.

WU42 changes only transport and repeated deterministic preparation: cache source-calendar day identity and immutable source-bundle intervals within their active catalog scope; transfer the two finalized V12 parent direction values to V16 instead of copying the entire research record; allocate V16/V17 records only after the original candidate gate; reuse the original V15 topology input for V17, with the original geometry routine as fallback. The inherited calculations, frozen model heads, BUY/SELL policies, independent specialist state, cooperative ledgers, downstream mechanisms and original research output are retained. Neither calendar assignment nor the causal deployed bundle selection is changed. The scoped cache is not serialized or learned and cannot select a source before its availability.

Build and run from the project root after restoring the WU40 parent artifacts:

```sh
bash recovery/build_wu42_reuse.sh
g++ -O3 -std=c++17 -Iwork/lifecycle_population/warm_lifecycle/native_overlay_wu42 recovery/wu42_source_fixture.cpp -o /tmp/wu42_fixture
/tmp/wu42_fixture
# Use the same environment, tape, checkpoint arguments and reporting as WU40.
bash recovery/run_wu42_reuse.sh --received-tape /path/to/existing/received-tape.bin --engineering-prefix 45000 --out /path/to/output
```

This is an engineering sample, not proof of profitability or an out-of-sample deployment guarantee. No duplicated quote tapes or research databases are included. See the machine-readable receipt for the measured result and approval status.
