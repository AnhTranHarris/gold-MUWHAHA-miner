# Dual-bound ledger quote retention — 2026-12-23

Parent: operational retirement commit `a45256d528da87d21b41d2c0e11c74bcfdc5afd0` and sealed bundle SHA-256 `49ff013f7438cee23376e05f83236eb3dc21bcef6d07efa7d34f5b774edaa1f7`.

## Engineering contract

* **120,000 market timestamp milliseconds AND at most the last 1,200 received quotes.** The current quote is included. Expire when age exceeds 120,000 ms or absolute quote ordinal age reaches 1,200. The benchmark 550 is informational, never a censoring threshold. Equal timestamps are legal; quote order is stable.
* Below the ceiling, the original per-quote inference, economic semantics and specialist authorities remain intact. Receipt snapshots, native ledgers and source anchors enforce the new horizon; the paired virtual publisher refuses a reference that is about to retire.
* One shared Profit/Loss extrema index uses exactly 1,200 leaf slots and 1,200 internal slots (38,400 bytes of extrema state, no reallocation). Circular addressing uses modulo 1,200. Leaves retired by market time are cleared or overwritten on the same received event. Expired ranges fail closed. Every incoming quote is processed even under overload. There is no separate raw quote buffer for each ledger.
* The other authorized one-hour market-geometry inputs and compact multi-timeframe state are not subject to the ledger's 120-second/1,200-quote evidence limit. A mapped backtest input tape is an external chronological source, not an operational trade archive. The 550 benchmark is not a sampling rule.
* If future live quote density exceeds 1,200 within 120 seconds, older ledger evidence is intentionally retired early. Incomplete counterfactual tickets whose fill is outside the shared window are censored; they are not reconstructed from the backing tape or given fabricated labels. Active real positions retain essential settlement identity only; they do not retain expired virtual history. No R03 ladder changes.
* This is an explicit research checkpoint, not an MT5 EA, production approval, or proof of walk-forward survival. MT5 must implement timer-based clock expiration when no ticks arrive. Raw ledger history cap does not imply all specialist/adaptive memory is limited to 1,200 quotes.

## Validation

`test_population.cpp`: chronological index-only traversal of the entire nine-month Coinexx tape. `test_range.cpp`: non-power-of-two ring extrema oracle and adversarial overflow with all ticks processed. `test_ledger.cpp`: dual bound, actual late settlement and inaccessible expired records. The 90k matched end-to-end operational witness confirms inherited behavior on that replay; see `receipts/ledger_quote_cap_receipt.json`. Existing full-engine throughput and RSS promotion gates remain outstanding.
