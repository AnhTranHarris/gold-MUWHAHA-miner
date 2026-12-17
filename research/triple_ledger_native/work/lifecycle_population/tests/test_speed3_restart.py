"""Engineering-only tests: exact arguments, bounded cache, durable restart witness."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"speed3"))
from tempfile import TemporaryDirectory
import csv,json
import numpy as np
from frozen_restart import FrozenMemo,key_args
from restart_witness import RestartWitness

def run():
    with TemporaryDirectory() as td:
        d=Path(td);identity='test-pin';db=d/'memo.sqlite'
        call=[];x=np.arange(12,dtype='f8').reshape(3,4)
        def calc(a):call.append(1);return a*a
        k=key_args(identity,'f',(x,),{})
        assert k!=key_args(identity,'g',(x,),{})
        assert k!=key_args(identity,'f',(x.copy(order='F'),),{})
        assert k!=key_args(identity,'f',(x.astype('f4'),),{})
        assert k!=key_args(identity,'f',(x+1,),{})
        m=FrozenMemo(db,identity,max_bytes=1024);f=m.wrap('f',calc)
        ref=f(x);assert np.array_equal(f(x),ref) and len(call)==1
        stats=m.checkpoint();assert stats['hits']==stats['misses']==1
        m.close()
        m=FrozenMemo(db,identity,max_bytes=1024);f=m.wrap('f',calc)
        assert np.array_equal(f(x),ref) and len(call)==1
        for i in range(20):f(x+i)
        assert m.checkpoint()['logical_cache_bytes']<=1024
        m.db.execute('UPDATE result SET digest=? WHERE k=?',(b'bad',k));m.db.commit()
        try:f(x);raise AssertionError('corrupt row accepted')
        except RuntimeError:pass
        m.close()
        scope={'pin':'original'};st=dict(received=2,required=3,offers=1,closed_trades=1,balance_cents=100,max_equity_drawdown_cents=0,max_equity_drawdown_pct=0,max_open_positions=1)
        (d/'restart_scope.json').write_text(json.dumps(scope));(d/'progress.json').write_text(json.dumps(st))
        (d/'trades.csv').write_text('id,cash\n1,100\n2,101\n')
        j=d/'replay.csv';j.write_text('id,cash\n1,100\n')
        w=RestartWitness(d,scope);w.verify(st,j);assert w.verified
        try:RestartWitness(d,{'pin':'changed'});raise AssertionError('changed source accepted')
        except ValueError:pass
        w=RestartWitness(d,scope)
        try:w.verify(dict(st,balance_cents=101),j);raise AssertionError('changed balance accepted')
        except RuntimeError:pass
    print(json.dumps({'memo_reopen':True,'exact_key':True,'bounded_payload':True,'corruption_rejected':True,'restart_scope_mismatch_rejected':True,'restart_state_mismatch_rejected':True,'committed_prefix_witness':True}))
if __name__=='__main__':run()
