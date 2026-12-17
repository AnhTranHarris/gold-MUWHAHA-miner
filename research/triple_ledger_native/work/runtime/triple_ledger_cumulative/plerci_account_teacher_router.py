"""Connect original isolated-account teachers to the six native recipients.

These are the preserved predicted/forced-side reference accounts, not newly
fitted Profit or Loss accounts. Do not treat shared reference labels as six
independent account outcomes. No fit, execution authority, or collateral write.
"""
import pandas as pd
from r99_r61_ordinary_consumers import LANES
from plerci_episode_branch_native_teachers import (
    D, native_episode_arguments, native_action_arguments,
    native_release_arguments)
from plerci_reserve_connection import W, paired_teacher_arguments
from plerci_month_daily_teacher_connection import complete_source_daily_arguments

REFERENCE = 'isolated-native-paired-account-reference'

class AccountTeacherRouter:
    def __init__(self, month, cutoff_ms):
        self.month = int(month)
        self.cutoff_ms = int(cutoff_ms)
        self.episodes = {}
        self.actions = {}
        self.release = {}
        self.reserve = {}
        self.daily = None
        self.unavailable = []
        self.rows = {}
        self.independent = {}
        # Historical exact daily-reset teacher; original source selection is
        # conditional WHATIF, not an independent forecast or native balance.
        if 3 <= self.month <= 9:
            try:
                self.daily = complete_source_daily_arguments(self.month, self.cutoff_ms)
            except FileNotFoundError as ex:
                self.unavailable.append(str(ex))
        # Preserve the original isolated policy domains, and do not reassign
        # the predicted or forced-direction reference to a Profit/Loss book.
        for domain in ('predicted', 'buy-only', 'sell-only'):
            for p in sorted((D / domain).glob('teachers_*.csv')):
                m = int(p.stem[-2:])
                if m >= self.month:
                    continue
                df = pd.read_csv(p)
                eligible = df[df.maturity < self.cutoff_ms]
                if len(eligible):
                    key = (domain, m)
                    self.episodes[key] = native_episode_arguments(m, domain, self.cutoff_ms)
                    self.rows[f'episode:{domain}:{m}'] = len(eligible)
        # The original action-conditioned source fits April and evaluates May
        # onward. Keep its genuine April paired arms, not later evaluation rows.
        if self.month > 4 and (D / 'predicted' / 'action_04.csv').is_file():
            self.actions[4] = native_action_arguments(4, 'predicted', self.cutoff_ms)
        natural = pd.read_csv(W / 'plerci_native_natural_with_veto.csv')
        stress = pd.read_csv(W / 'plerci_native_stress_with_veto.csv')
        for name, df in [('natural', natural), ('stress', stress)]:
            if not df.evidence_origin.eq(REFERENCE).all() or not (df.maturity >= df.ms).all():
                raise ValueError('foreign paired account reference')
            # A maturity timestamp alone is not permission to include a
            # forward-month account. Preserve the original prior-month split.
            self.rows[name] = int(((df.month < self.month) & (df.maturity < self.cutoff_ms)).sum())
        natural = natural[(natural.month < self.month) & (natural.maturity < self.cutoff_ms)].copy()
        stress = stress[(stress.month < self.month) & (stress.maturity < self.cutoff_ms)].copy()
        if len(natural) or len(stress):
            # Original release helper filters by maturity; actual full-month
            # cutoff must precede the forward-month first quote. Confirm that
            # its archived population is identical to the eligible population.
            for name, df in [('natural', natural), ('stress', stress)]:
                binding, count = native_release_arguments(self.cutoff_ms, name)
                if count != len(df):
                    raise ValueError('release reference violates prior-month cutoff')
                self.release[name] = binding
            self.reserve, self.reserve_counts = paired_teacher_arguments(
                natural, stress, self.cutoff_ms,
                W / 'deferred_reserve_models' / f'm{self.month:02}' / 'native_isolated_reference',
                evidence_origin=REFERENCE)
        else:
            self.reserve_counts = {}
        # Each recipient can retrieve original whole-account context. A shared
        # reference object stays shared; it is not six independent samples.
        self.lanes = {}
        for b,s,t,ts in LANES:
            teacher = (b,s) if t == -1 else (t,ts)
            directional = 'buy-only' if teacher[1] == 0 else 'sell-only'
            self.lanes[b,s,t,ts] = dict(teacher=teacher,
                episode={k:v for k,v in self.episodes.items() if k[0] in ('predicted', directional)},
                action=self.actions, release=self.release, reserve=self.reserve,
                daily=self.daily, provenance='original-isolated-account-reference-only',
                independent_account=None)

    def attach(self, capital, episode, branch, reserve):
        self.reserve_receiver = reserve
        # Same lane index is exposed at all original account-level consumers.
        for receiver in (capital, episode, branch, reserve):
            receiver.native_account_teacher_router = self
        return self.receipt()

    def connect_native_cohorts(self,month,q,z,e,out,records):
        # The three historical books have common original actual anchors;
        # never reinterpret a retrospective path as an independent live policy.
        from plerci_book_account_connection import BookAccountCohorts
        self.native_cohorts=BookAccountCohorts(month,q,z,e,out,records)
        for lane in self.lanes.values():
            lane['native_conditional_account']=self.native_cohorts.plan(*lane['teacher'])
        return dict(specialists=len(self.native_cohorts.cohorts),recipient_lanes=len(self.lanes),
            book_cohorts={f'{b}-{d}':{'known':c['known'],'universe':c['universe']} for (b,d),c in self.native_cohorts.cohorts.items()},
            independently_fitted_policies=0,fit_called=False,authority_changed=False)

    def bind_independent(self, book, side, natural, stress, *, evidence_origin):
        """Existing original paired-account receiver, not a manufactured schedule.

        Invoke only with genuinely generated, independently executed account
        branches. This method binds original learner arguments; it never fits.
        The reference populations constructed above cannot enter this route.
        """
        if not evidence_origin or evidence_origin.startswith(('original-', 'isolated-native-')):
            raise ValueError('shared source references cannot be independent teachers')
        if not len(natural) and not len(stress):
            raise ValueError('no independent account observations')
        for a in (natural, stress):
            if not (a.month < self.month).all():
                raise ValueError('independent account teacher must precede forward month')
        binding = self.reserve_receiver.bind_independent_teacher(
            book, side, natural, stress, self.cutoff_ms, evidence_origin=evidence_origin)
        self.independent[book,side] = binding
        for lane in self.lanes.values():
            if lane['teacher'] == (book,side):
                lane['independent_account'] = binding
        return binding

    def receipt(self):
        return dict(month=self.month, cutoff_ms=self.cutoff_ms,
                    recipient_lanes=len(self.lanes),
                    specialists=len({v['teacher'] for v in self.lanes.values()}),
                    cross_book_side_paths=sum(k[2]>=0 for k in self.lanes),
                    reference_rows=self.rows,
                    episode_domains=len(self.episodes),
                    action_source_months=list(self.actions),
                    reserve_reference_heads=len(self.reserve),
                    reserve_reference_rows=self.reserve_counts,
                    daily_reference_bound=self.daily is not None,
                    independent_account_teachers=len(self.independent),
                    unavailable=self.unavailable, reference_only=True,
                    fit_called=False, authority_changed=False)
