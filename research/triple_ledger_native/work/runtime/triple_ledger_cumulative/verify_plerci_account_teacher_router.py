"""Bounded source-reference connection witness; no model fitting."""
import json
from pathlib import Path
from types import SimpleNamespace
from plerci_account_teacher_router import AccountTeacherRouter

ROOT = Path(__file__).resolve().parent
if __name__ == '__main__':
    reports=[]
    for month in (2,5,6):
        # Use original recorded first quote, never a calendar approximation.
        if month == 2:
            from plerci_reserve_connection import qload
            cutoff=int(qload(2)['t'][0])
        else:
            cutoff=json.loads((ROOT/f'plerci_daily_full_source_m{month-1:02}_receipt.json').read_text())['cutoff_ms']
        router=AccountTeacherRouter(month,cutoff)
        receivers=[SimpleNamespace() for _ in range(4)]
        result=router.attach(*receivers)
        assert len(router.lanes)==30 and all(x.native_account_teacher_router is router for x in receivers)
        assert result['independent_account_teachers']==0 and all(v['independent_account'] is None for v in router.lanes.values())
        if month==6:
            assert result['reserve_reference_heads']==96 and result['episode_domains']==6 and result['action_source_months']==[4]
            try:router.bind_independent(1,0,None,None,evidence_origin='isolated-native-paired-account-reference')
            except ValueError:pass
            else:raise AssertionError('reference promoted')
            result['reference_promotion_rejected']=True
        reports.append(result)
        print(json.dumps(result),flush=True)
    out=dict(runs=reports,driver_wired=True,fit_called=False,authority_changed=False,full_cumulative_replay=False,independent_account_teacher_producer_available=False,
             scope='actual archived account reference rows; receiver attachment witness, not new native branch execution')
    (ROOT/'plerci_account_teacher_router_receipt.json').write_text(json.dumps(out,indent=2)+'\n')
