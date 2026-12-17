"""Fail-closed comparison against a prior durable settlement frontier.
Replayed native state, not a fabricated continuation from balance alone."""
from pathlib import Path
import json,csv
class RestartWitness:
    def __init__(self,folder,scope):
        p=Path(folder)
        if json.loads((p/'restart_scope.json').read_text())!=scope:
            raise ValueError('Prior replay scope or model/software/tape identity differs')
        self.old=json.loads((p/'progress.json').read_text())
        self.ordinal=int(self.old['received'])
        with (p/'trades.csv').open(newline='') as f:
            rows=list(csv.reader(f))
            if len(rows)<1+self.old['closed_trades']:raise ValueError('Prior journal truncated')
            # A crash may leave an uncommitted suffix. Compare the exact
            # settlement prefix pinned by the atomic progress JSON.
            self.rows=rows[:1+self.old['closed_trades']]
        self.verified=False
    def verify(self,progress,journal):
        if self.verified or progress['received']<self.ordinal:return
        if progress['received']!=self.ordinal:raise RuntimeError('Replay did not visit the exact committed restart frontier')
        for k in ('received','required','offers','closed_trades','balance_cents','max_equity_drawdown_cents','max_equity_drawdown_pct','max_open_positions'):
            if progress[k]!=self.old[k]:raise RuntimeError(f'Restart state witness mismatch: {k}')
        with Path(journal).open(newline='') as f:rows=list(csv.reader(f))
        if rows!=self.rows:raise RuntimeError('Restart settled trade witness mismatch')
        self.verified=True
