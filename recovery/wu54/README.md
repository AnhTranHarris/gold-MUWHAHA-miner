# WU54 — native lifecycle event frontier

Protected parent: WU44, commit 402d1004eb91a9f5244419c2cfb388ec24cf9f27. This is an isolated native candidate, not a trained strategy or a new account policy.

## Replacement design

- Hypothetical adaptive clocks with the same last event, band, and state have identical future eligibility transitions until their count cap. The least count dominates all higher counts; saturated clocks cannot emit. The union of branch events is preserved.
- The 4D horizon surface uses an ordered deadline calendar. Stable contract ordinals restore the original emission order for simultaneous deadlines. A trigger at a given quote never settles at that same quote.
- The one bounded received-only bid/ask range index supplies exact integer extrema for every active side and horizon. The query memo shares identical received ranges at a frontier; eviction falls back to an exact scan of the already received prefix.
- The 4B competing-barrier envelope, 4E paired latency deadlines, and 4F sequence deadlines skip identity transitions only. Their thresholds, horizon lengths, event outcomes, independent BUY/SELL state, and journal records are unchanged.
- The transient calendars and range index are not stored as historical ledger data. On checkpoint export, active original contracts are materialized into the original format; on restoration, transient state is rebuilt from that format.

## Reproduce

Restore the protected WU44 source and pinned tape using the existing root recovery manifest. Build WU44 first. Then run:

    python recovery/wu54/install_candidate.py
    python recovery/wu54/build_frontier.py
    g++ -O3 -std=c++17 recovery/wu54/test_frontier.cpp -o /tmp/wu54_fixture
    /tmp/wu54_fixture
    bash recovery/wu54/run_candidate.sh --out "$PWD/recovery/wu54/new_replay"
    python recovery/wu50_reference_fingerprint.py recovery/wu54/new_replay --verify recovery/WU44_45000_QUALITY_FINGERPRINT.json

The original protected WU44 binary stays the default; the new native engine is selected only with TL_WU54_FRONTIER=2. No model fitting or direction/profit optimization. Full quality acceptance uses the existing complete 45,000 quote fingerprint, not an isolated kernel benchmark. Timing includes the matched mature profiling scope. This test is not a nine-month or live walk-forward demonstration.
