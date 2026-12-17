"""Focused new interface witness on the preserved real-quote account journal.
The archived offer universe and native settlement ledger are joined by exact fill
and actual trade identity, not claimed as regenerated ordinary union callbacks.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import ctypes as C,json,subprocess,tempfile,hashlib
from pathlib import Path
import numpy as np
from r99_book_connection import ROOT,SourceMath,R99BookConnection,ORIGINS
from v16_source import OriginalV16
from plerci_opportunity_teacher_connection import native_book_records
W=ROOT
p=W.parent/'tl_range05_scratch/raw/month02.bin';q=np.memmap(p,np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]),'r')[:35116]
z=dict(np.load(W/'plerci_chain_native_actual_fixture.npz'));assert hashlib.sha256(memoryview(q)).hexdigest()==str(z['quote_hash'])
u=np.load(W/'v16_archive_union_all_months.npz');f=u['f2'];j=np.searchsorted(f,len(q),'left');f=np.ascontiguousarray(f[:j],'i4');mask=np.ascontiguousarray(u['mask2'][:j],'i4');p0=np.ascontiguousarray(u['p2'][:j],'i1')
with tempfile.TemporaryDirectory(prefix='r99_book_') as d:
    d=Path(d);q.tofile(d/'q');f.tofile(d/'f');subprocess.run(['g++','-O3','-std=c++17',str(W/'original_v16/scan.cpp'),'-o',str(d/'scan')],check=True);subprocess.run([str(d/'scan'),str(d/'q'),str(d/'f'),str(d/'x'),str(d/'y'),'0'],check=True);x=np.fromfile(d/'x','f4').reshape(-1,140);y=np.fromfile(d/'y','i4').reshape(-1,5)
corrected=np.load(W/'v16_archive_union_corrected_masks.npz');assert np.array_equal(corrected['f2'][:j],f);rawmask=corrected['mask2'][:j]
source=OriginalV16();S=source.static(2,x,mask,p0);dt=np.ascontiguousarray(q['t'][f-1]);t=np.ascontiguousarray(q['t'][f]);rows=[]
for i in range(len(f)):
    br=np.stack([S[i,618+86*m+2:618+86*m+58].reshape(4,7,2)[2] for m in range(2)])
    for m in range(2):
        if source.fb[m,2][9]:br[m]=0
    rows.append(dict(d=int(f[i]-1),dt=int(dt[i]),t=int(t[i]),p=p0[i],mask=mask[i],raw_mask=rawmask[i],x=S[i],branch=br))
a=dict(dt=dt,t=t,p=p0,mask=mask,x=x,y=y,f=f);route=source.batch(2,a,S);scheduled=route[:,16+12]>=0
assert np.array_equal(f[scheduled],z['f'][::2]),(scheduled.sum(),len(z['f'])//2)
ids=np.flatnonzero(z['out'][:,0]==1);o=z['out'][ids];units=o[:,16];assert np.all(units>0)
anchors=np.ascontiguousarray(np.column_stack([z['f'][ids],np.where(o[:,14],o[:,1],-1),z['s'][ids],units,np.where(o[:,14],o[:,5]//units,0)]),'i8');d=np.empty((len(ids),23),'i8');l=np.empty_like(d)
lib=C.CDLL(str(W/'plerci_native_book_reference.so'));fn=lib.ledger_reference;P=C.c_void_p;fn.argtypes=[P,C.c_int,P,C.c_int,P,P];fn.restype=C.c_int;assert fn(q.ctypes.data,len(q),anchors.ctypes.data,len(anchors),d.ctypes.data,l.ctypes.data)==len(ids)
records=native_book_records(q,z['f'],z['s'],z['out'],d,l)
conn=R99BookConnection(q,2,rows,np.stack([source.th[m,2][9] for m in range(2)]),np.array([source.fb[m,2][9] for m in range(2)]),records,complete_offer_journal=True,source_domain='archived-original-offer-prefix + preserved native account settlement journal')
cut=int(q['t'][-1]);r=conn.receipt(cut);assert r['recipient_lanes']==30 and r['recipient_origins']==54 and r['missing_source_records']==0
known=np.repeat((y[:,0]>0)[:,None],2,axis=1);ready=np.broadcast_to(t[:,None]+32001,(len(t),2)).copy();counts=0
for mode in range(2):
    th=source.th[mode,2][9].copy();score=np.stack([v['branch'][mode] for v in rows]);
    if source.fb[mode,2][9]:th[:]=np.inf
    co,st,chosen,rd,unknown,compared=conn.math.counter(dt,t,p0[:,mode],mask,score,th,y[:,1:3],known,ready,0,cut)
    original=np.empty_like(co);st0=np.empty_like(st);ch=np.empty_like(chosen)
    inp=[np.ascontiguousarray(v) for v in (dt,t,p0[:,mode],mask,score,th,y)]
    conn.math.lib.policy_counter(len(f),*[v.ctypes.data for v in inp],original.ctypes.data,st0.ctypes.data,ch.ctypes.data)
    np.testing.assert_array_equal(st,st0);np.testing.assert_array_equal(chosen,ch);mature=rd>=0;np.testing.assert_array_equal(co[mature],original[mature]);counts+=int(mature.sum())
    for state in range(7):
        a=conn.original_reference_query(mode,len(f)//2,state);expected=S[len(f)//2,618+86*mode+58:618+86*mode+86].reshape(2,7,2)[0,state]
        np.testing.assert_allclose(a['scores'],expected,rtol=2e-5,atol=2e-5)
strict=0
for mode in range(2):
    for origin in ORIGINS:
        a=conn.lane(mode,origin,cut);assert np.all(a['ready_ms']<cut);assert a['direct_all'][1].shape[1]==318
        if a['pairs'] is not None:assert np.all(a['pairs'][:,4:6]<cut)
        for role,job in a['jobs'].items():
            X=job.arguments['X'];Y=job.arguments['Y'];assert len(X)==len(Y) and X.shape[1]==(318 if role=='direct' else 239) and not X.flags.writeable
            strict+=1
r.update(status='PASS_R99_BOOK_COUNTER_AND_ORIGIN_TEACHER_INTERFACE',native_account_admitted=int(len(ids)),native_account_closed=int(z['out'][:,14].sum()),original_counter_mature_comparisons=counts,original_reference_state_forecasts=28,strict_fit_argument_checks=strict,full_native_union_replay=False,trained_cooperation=False,protected_authority_changed=False)
(W/'r99_book_connection_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items() if k not in ('by_origin','empty_or_censored_origins')},indent=2))
