"""Connection-only handoff of committed original native histories.

No fitting, new policy, replacement prior, or account authority. A diagnostic
prefix is never admitted as a full-month history. Native HFT10 broad-R99
proposals are not relabelled as original transfer/fresh research schedules.
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import ast
import hashlib
import json
import numpy as np

W = Path(__file__).resolve().parent

def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

@lru_cache(maxsize=9)
def tape_info(raw_root, month):
    tape = Path(raw_root) / f'month{month:02}.bin'
    from plerci_book_account_connection import original_tape_pin
    if digest(tape) != original_tape_pin(month):
        raise ValueError(f'foreign native quote tape {month}')
    from v12_full_month_inputs_archive_parity import QT
    q = np.memmap(tape, QT, 'r')
    return tape, len(q), int(q['t'][-1])

@dataclass(frozen=True)
class CommittedHistory:
    month: int
    path: Path
    receipt: Path
    tape: Path
    sha256: str
    count: int
    last_ms: int

    @classmethod
    def find(cls, output, raw_root, month, folder, key, cutoff):
        output = Path(output)
        path = output / folder / f'month{month:02}.npz'
        if not path.is_file():
            return None
        tape, count, last_ms = tape_info(str(raw_root), month)
        receipt = output / f'ordinary_triple_ledger_m{month}_{count}_receipt.json'
        if not receipt.is_file():
            return None
        proof = json.loads(receipt.read_text())
        p = proof.get(key, {})
        if not p.get('complete_month', p.get('complete_native_month', False)) or not proof.get('execution_parity'):
            return None
        if int(proof['month']) != month or int(proof['quotes']) != count or proof.get('authority_changed', False) or p.get('fit_called', False):
            raise ValueError('foreign committed native history receipt')
        sha = digest(path)
        if sha != p.get('history_sha256') or last_ms >= cutoff:
            raise ValueError('native prior checksum or chronological frontier')
        return cls(month, path, receipt, tape, sha, count, last_ms)

class HFT10PriorHistory:
    def __init__(self, output, raw_root, month, cutoff):
        self.month, self.cutoff = int(month), int(cutoff)
        self.refs = {}
        for m in range(1, month):
            folder, key = ('hft10_january_native_history', 'hft10_january_native') if m == 1 else ('hft10_native_history', 'hft10_native')
            ref = CommittedHistory.find(output, raw_root, m, folder, key, self.cutoff)
            if ref is not None:
                self.refs[m] = ref

    @staticmethod
    def read_lane(ref, key, cutoff, *, require_complete=True):
        # Existing reader preserves all original source field layouts.
        from hft10_trajectory_connection import load_history
        if digest(ref.path) != ref.sha256:
            raise ValueError('HFT10 history changed')
        with np.load(ref.path, allow_pickle=False) as data:
            meta = json.loads(str(data['meta']))
        if (meta['month'] != ref.month or meta['quote_count'] not in (ref.count, ref.count-1) or meta['cutoff_ms'] > cutoff or (require_complete and not meta['complete_history']) or meta['fit_called'] or meta['authority_changed']):
            raise ValueError('HFT10 prior scope')
        # A committed full history must contain precisely the authenticated quote tape.
        from v12_full_month_inputs_archive_parity import QT
        q = np.memmap(ref.tape, QT, 'r')[:meta['quote_count']]
        if meta['cutoff_ms'] != int(q['t'][-1])+1 or hashlib.sha256(memoryview(q)).hexdigest() != meta['quote_sha256']:
            raise ValueError('HFT10 history quote provenance')
        match = next((x for x in meta['lanes'] if ast.literal_eval(x['key']) == key), None)
        if match is None:
            raise KeyError('no published HFT10 recipient lane')
        lane, role = key
        teacher = lane[:2] if role == 'own' else lane[2:]
        if tuple(match['teacher_role']) != teacher:
            raise ValueError('HFT10 recipient ownership')
        a = load_history(ref.path, key)
        if len(a['ready']) and np.any(a['ready'] >= cutoff):
            raise ValueError('HFT10 unmatured earlier proposals')
        for kind in ('teacher', 'packed'):
            v = a[kind]
            if len(v['s']) and not np.all(v['s'] == teacher[1]):
                raise ValueError('HFT10 foreign directional source')
        return a

    def source_teacher(self, key):
        m = self.month - 1
        if m not in self.refs:
            raise FileNotFoundError(f'complete HFT10 source teacher month {m:02} unavailable')
        ref = self.refs[m]
        if m == 1:
            from hft10_january_teacher_connection import load_january
            # January's original separate source teacher and no proposal bank.
            return load_january(ref.path, key, ref.sha256, self.month, self.cutoff)
        return self.read_lane(ref, key, self.cutoff)['teacher']

    def broad_proposals(self, key):
        from hft10_trajectory_connection import J10, pinned
        missing = [m for m in range(2, self.month) if m not in self.refs]
        if missing:
            raise FileNotFoundError(f'complete prior HFT10 proposal months unavailable: {missing}')
        if self.month == 2:
            # The original February geometry bank is empty, not January source teachers.
            with np.load(pinned('teacher_1.npz'), allow_pickle=False) as z:
                return {k:z[k][:0] for k in z.files if k != 'recorded'}
        rows = [self.read_lane(self.refs[m], key, self.cutoff)['packed'] for m in range(2, self.month)]
        if any(np.any(v['ci'] != 0) for v in rows):
            raise ValueError('foreign HFT10 broad route')
        return J10[False].cat(rows)

    def attach(self, receiver):
        receiver.prior_history = self
        return self.receipt()

    def receipt(self):
        return dict(available_months=sorted(self.refs), missing_months=[m for m in range(1,self.month) if m not in self.refs], source_teacher_month=self.month-1, native_proposal_domain='broad R99 ci=0 only', transfer_fresh_not_substituted=True, fit_called=False, authority_changed=False)

class LifecyclePriorHistory:
    """Original H01 immediate preceding-month fold, with native endpoint censoring."""
    def __init__(self, output, raw_root, month, cutoff):
        self.month, self.cutoff = int(month), int(cutoff)
        self.ref = CommittedHistory.find(output, raw_root, month-1, 'h00_h01_native_history', 'h00_h01_native', cutoff) if month>1 else None

    @staticmethod
    def reopen(ref, cutoff, *, require_complete=True):
        from h00_h01_lifecycle_connection import LifecycleReceiver
        from v12_full_month_inputs_archive_parity import QT
        q = np.memmap(ref.tape, QT, 'r')
        a = LifecycleReceiver.from_history(ref.path, q, ref.sha256)
        if a.month != ref.month or (require_complete and not a.complete_native_month) or int(a.q['t'][-1]) >= cutoff:
            raise ValueError('H01 earlier history scope')
        return a

    @lru_cache(maxsize=1)
    def history(self):
        if self.ref is None:
            raise FileNotFoundError('complete original preceding H01 native history unavailable')
        return self.reopen(self.ref, self.cutoff)

    def arguments(self, key):
        return self.history().deferred(key, self.cutoff)

    def attach(self, receiver):
        from functools import partial
        receiver.prior_history = self
        for key, plan in receiver.fit_bindings.items():
            plan['previous_native_fold'] = partial(self.arguments, key)
        return dict(source_month=self.month-1, available=self.ref is not None, recipient_origins=len(receiver.fit_bindings), fit_called=False, authority_changed=False)

class PLERCIPriorAccounts:
    """Authenticated earlier native cohorts with original branch producers.

    One account-cohort producer per original month/book/side. Recipient routes
    share that evidence; they do not create additional independent samples.
    The actual source branch functions remain unchanged. The later consumer
    can invoke the original argument builders only on complete earlier months.
    """
    def __init__(self, output, raw_root, month, cutoff):
        self.output, self.month, self.cutoff = Path(output), int(month), int(cutoff)
        self.refs = {}
        for m in range(4,month):
            ref = CommittedHistory.find(output, raw_root, m, 'plerci_book_account_inputs', 'plerci_book_account_inputs_native', self.cutoff)
            if ref is not None:
                self.refs[m] = ref

    @lru_cache(maxsize=1)
    def cohort(self, m):
        from plerci_book_account_connection import reload_inputs
        ref = self.refs[m]
        if digest(ref.path) != ref.sha256:
            raise ValueError('PLERCI earlier cohort changed')
        return reload_inputs(ref.path, ref.tape, receipt=ref.receipt)

    def produce(self, m, book, side):
        from plerci_book_account_connection import original_arguments
        if m not in self.refs or m >= self.month:
            raise FileNotFoundError('complete earlier PLERCI cohort unavailable')
        result = self.cohort(m).produce(book, side)
        if result is None:
            return None
        if result['bounded']:
            raise ValueError('bounded PLERCI branch cannot seed later month')
        # Original argument builders retain source-specific windows and
        # original action-month restrictions, not a universal merged learner.
        return original_arguments(result, self.cutoff, self.output/'deferred_plerci_prior'/f'm{self.month:02}'/f'source{m:02}')

    def attach(self, router):
        from functools import partial
        for lane in router.lanes.values():
            b,s = lane['teacher']
            lane['prior_native_conditional_accounts'] = {m:partial(self.produce,m,b,s) for m in self.refs}
        router.prior_native_accounts = self
        return dict(available_months=sorted(self.refs),missing_months=[m for m in range(4,self.month) if m not in self.refs], recipient_lanes=len(router.lanes), conditional_reference_only=True, independent_fitted_accounts=0, fit_called=False, authority_changed=False)
