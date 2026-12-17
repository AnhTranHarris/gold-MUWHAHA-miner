"""Authentic later source query for readiness checks; no calibration or fit."""
from pathlib import Path
import numpy as np
from v9_source import ROW
from v12_source import ROOT
from r66_r68_connection import QT,digest
E=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('reason','<i4'),('native','<i4'),('y','<i4',(2,))],align=True)
def later_query(source,mode,month=4):
    T=ROOT.parent/'tl_r66_scratch';raw=ROOT.parent/'tl_range05_scratch/raw'/f'month{month:02}.bin'
    pins={Path(p).name:h for h,p in (x.split() for x in (ROOT/'original_v12/DEPENDENCIES.sha256').read_text().splitlines())}
    assert digest(raw)==pins[raw.name]
    q=np.memmap(raw,QT,'r');z=np.load(T/f'upstream_{month}.npz');a=np.fromfile(T/f'n{month}.bin',ROW);e=np.fromfile(T/f'e{month}.events',E)
    assert digest(T/f'e{month}.events')==pins[f'e{month}.events']
    candidates=np.flatnonzero((z['parent'][:,5 if mode==0 else 8]>=0)&(z['archived_upstream'][:,mode*10:mode*10+10]>=0).all(axis=1))
    assert len(candidates);i=int(candidates[0]);f=int(z['f'][i]);g=int(z['g'][i]);dt=int(z['dt'][i]);t=int(z['t'][i]);assert int(q['t'][f-1])==dt and int(q['t'][f])==t
    j=np.flatnonzero(a['f']==f);kind='native'
    if not len(j):j=np.flatnonzero(e['f']==f);kind='event'
    assert len(j)==1;j=int(j[0]);k='native' if kind=='native' else 'features';p=T/f'e{month}.{k}';assert digest(p)==pins[p.name]
    features=np.memmap(p,'f4','r').reshape(-1,60)[j];np.testing.assert_array_equal(features,z['features'][i])
    dc=np.memmap(T/f'dc{month}.{kind}','f4','r').reshape(-1,2,80)[j]
    x=source.static(month,[g],dc,features)[0];parent=z['parent'][i];out=np.full(28,-3,'i4')
    for m in (0,1):
        off=14*m;out[off]=source.parent_side(parent,m);out[off+1:off+11]=z['archived_upstream'][i,10*m:10*m+10];out[off+11:off+13]=z['expected'][i,3*m+1:3*m+3];out[off+13]=int(source.fields(x,m)[0][0]>0)
    return dict(month=month,g=g,dt=dt,t=t,decision=f-1,x=x,parent=parent,out=out,source='authenticated April tape and archived upstream source outputs; diagnostic only')

def check(inputs):
    queries={m:later_query(inputs.source,m) for m in (0,1)}
    bindings=[]
    for recipient,histories in [(None,inputs.calibration),*inputs.peer_calibration.items()]:
        for h in histories:
            query=queries[h.mode];a,b,c=inputs.bind_original_source_calibration(h,query)
            assert a.arguments and b.arguments and c
            try:inputs.bind_original_source_calibration(h,dict(query,month=h.month))
            except ValueError:pass
            else:raise AssertionError('accepted same-month calibration')
            try:inputs.bind_agreement_threshold(h,np.zeros(len(h.Y),'f4'),h.ready_ms,h.ready_ms-1,query['month'],query['dt'])
            except ValueError:pass
            else:raise AssertionError('accepted target-time forecast')
            bindings.append(dict(recipient=recipient,book=h.book,mode=h.mode,rows=len(h.Y),peer_signature=True,hierarchy_signature=True,agreement_fit_signatures=len(c),causal_rejections=2,query_ordinal=query['decision']))
    assert bindings and {r['recipient'][0] for r in bindings if r['recipient'] is not None}=={0,1,2}
    return bindings
