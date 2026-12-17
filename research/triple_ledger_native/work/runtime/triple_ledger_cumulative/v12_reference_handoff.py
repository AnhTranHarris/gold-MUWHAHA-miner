"""Ordinary driver handoff to the existing V12 chronological learner.
Original reference windows and genuine native histories remain distinct.
No fit, calibration selection, or execution authority.
"""
from pathlib import Path
import json
from v12_disk_pretraining_driver import V12DiskPretrainingDriver
from r66_r68_connection import digest
W=Path(__file__).resolve().parent
class V12ReferenceHandoff:
    def __init__(self, month, raw_dir, output_dir, query_ms):
        self.month=int(month);self.raw=Path(raw_dir);self.output=Path(output_dir);self.query_ms=int(query_ms);self.root=self.raw.parent.parent
        if not 1<=self.month<=9:raise ValueError('original month')
    def prior_paths(self):
        paths=[]
        for m in range(max(1,self.month-4),self.month):
            p=self.output/'v12_native_history'/f'month{m:02}.npz'
            n=(self.raw/f'month{m:02}.bin').stat().st_size//16
            r=self.output/f'ordinary_triple_ledger_m{m}_{n}_receipt.json'
            if not p.exists() or not r.exists():return None
            proof=json.loads(r.read_text()).get('r66_r68_native',{})
            if not proof.get('complete_month') or proof.get('history_sha256')!=digest(p):raise ValueError('unsealed prior V12 native history')
            paths.append(p)
        return paths
    def driver(self,diagnostic_paths=None):
        paths=self.prior_paths() if diagnostic_paths is None else diagnostic_paths
        if paths is None:raise FileNotFoundError('complete prior V12 native months unavailable')
        return V12DiskPretrainingDriver(self.root/'tl_r66_scratch',self.raw,self.root/'tl_v12_complete_work',self.root/'AOVL30_v11_trajectory_opportunity_research.zip',paths,W/'v12_chronological_connection_receipt.json',self.output/'v12_disk_history_cache')
    def plans(self,mode):
        if self.month==1:return
        yield from self.driver().recipients(self.month,self.query_ms,mode)
    def attach(self,inputs):
        inputs.chronological=self
        paths=self.prior_paths()
        return dict(month=self.month,reference_months=list(range(max(1,self.month-4),self.month)),reference_provider='V12DiskPretrainingDriver',native_prior_months_available=paths is not None,prior_native_count=len(paths or []),recipient_lanes=len(inputs.own),incoming_side_paths=len(inputs.pairs),original_schedules=2,training_eligible=False,fit_called=False,authority_changed=False)
