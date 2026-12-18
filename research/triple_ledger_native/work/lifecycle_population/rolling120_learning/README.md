# Rolling120 — bounded derived memory and causal adaptive learning
2026-12-17 | Separate engineering candidate, based on rolling120 commit b8a3a398e19df0db0fca2fc02c228cbd331822d3.
Do not overwrite the retained incumbent or deploy this January engineering candidate as a qualified live EA.

## Architecture
- Actual, Maximum Profit, and Maximum Loss raw ledger rows still use the exact 120,000 ms inclusive fill clock. Investor settlement journal and ordinal-only coverage journal are independent reporting outputs, not predictive inputs.
- Native specialist contexts (all four recipient lanes), cooperative contexts, route publications and advanced-source book frames/targets use timed sparse storage. Expiry occurs on every received quote after the prior decision; absolute ordinal ABI stays stable. AOVL raw replicated book records and corresponding recipient links expire with the underlying settled anchor. Open obligations retained for settlement are not live R99 training history.
- Native V16 releases completed source-teacher rows after the original 125-second maturity obligation; the Python source-offer cache retains only active window and pending obligations. V12 January completed label rows expire; frozen model weights and original long market/timeframe lookbacks remain separate.
- The existing ridge regularizer, side-specific nonlinear basis, original seven-state direct target, economic/virtual orientation targets and R61 source/local/actual/orientation formulas remain in use. Online updates use rank-one Sherman–Morrison (same normal equation as Woodbury residual) to accumulate fixed-size learned precision and coefficients, not a list of expired trades. Four distinct genuine observations remain mandatory; the original R61 local support is >500. Actual, Profit and Loss heads are separately fitted; Max Loss entry authority remains zero as explicitly selected for the baseline.
- Source teacher releases are stamped no earlier than the next witnessed offer's fill time, and only consumed once that timestamp is strictly earlier than the decision. The separate book teacher uses only independently matured values delivered before the live cutoff, exact captured reservation slots and original 90s counter; its 125s embargo is never shortened. Missing comparisons are censored, not zero labels. Any pending label witness older than 120 seconds is isolated from the online book connection; it is deleted after its teaching obligation. No MT5 settlement log is read for forecasts.
- Persisted model parameters are deliberately not a rolling trade archive. They learn cumulatively during January; they are not a demonstrated long-horizon forgetting/regime policy, and this candidate has no cross-month learned-state promotion or restart checkpoint. Later months require causal catalog/hierarchy qualification. Source-stage market/teacher archives outside the actual/profit/loss book receiver (e.g., AOVL probes, HTF quote source, non-V16 source diagnostic archives) and reporting arrays have not been universally compacted. Do not delete them indiscriminately: they include separate inherited mechanisms.

## Build/test
Restore the previous recovery package and pinned parent source artifacts; work from this directory:
```sh
python build_candidate.py
OPENBLAS_NUM_THREADS=1 python test_learning.py
g++ -O2 -std=c++17 -I native_overlay/parent/dual test_slots.cpp -o test_slots
./test_slots
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 ./launch.sh january /absolute/new/qc --prefix 30000
```
No quote dataset is included; the inherited Coinexx tape is referenced unchanged. This launcher intentionally accepts January engineering only.

## QC
Independent native timed window: 10,000 ordinals, 1M capacity, 121 max resident, exact boundary. Three separate regularized rank-one heads compared against batch solve with 1e-9 tolerances; minimum support and duplicate rejection passed. Native delayed independent-book branch: 210 mature cases exact state/cash/count parity with original full-history counter; maturity boundary guards passed.

30,000 chronological quotes: 223 offers, 66 entries, 65 settled, 63 expired anchors, 3 resident, max 4. Full R99 surfaces 64 (previous 0); all 16 applicable independent R99 book/side/role heads produced eligible predictions; R61 packets 67. P&L -$10.18 vs rolling120 -$13.43, not a profitability qualification. Elapsed 36.117s, versus 32.895s before the learner was restored.

100,000 chronological quotes: 300 offers, 121 entries and settlements, all 121 expired, maximum 5 resident per native book. All five measured native derived context stores ended empty. 30 adaptive heads, 2,350 independent head updates, fixed 13,703,856 bytes learned coefficient/precision state (same size as 30k). Full R99 141, R61 144 packets. First 65 settled journal rows exactly equal to 30k run. P&L -$18.06, cash starting $100k, lot 0.01, one position at a time, inherited lifecycle; 77.192s. Neither historical prefix is an out-of-sample or walk-forward deployment qualification.
