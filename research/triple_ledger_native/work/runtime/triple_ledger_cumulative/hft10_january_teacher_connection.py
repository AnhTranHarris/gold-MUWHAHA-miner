"""January native HFT10 source teachers, no fabricated January prediction bank.
Original source geometry and eligibility. Independent signed native endpoints,
with the inherited Loss objective, and recipient/teacher identities retained.
"""
from hft10_trajectory_connection import J10,P9,H7,ro,pinned
from pathlib import Path
import hashlib,json
import numpy as np


def publish_january(q,lanes,cutoff,complete,path):
    q=q[:cutoff+1];pre=H7.prefix(q);packets={};routes={};endpoints={}
    for lane,records in lanes.items():
        lane=tuple(lane)
        for role,idx in [('own',4),('peer',5)]:
            if role=='peer' and lane[2]<0:continue
            teacher=lane[:2] if role=='own' else lane[2:]
            keys=[]
            for row in records:
                e=row[idx];b,s=map(int,e[4:6]);f,ready,ex,cash=map(int,(e[1],e[8],e[10],e[9]))
                if (b,s)!=teacher:raise ValueError('teacher identity')
                if not 0<=f<ex<=ready<cutoff:continue
                if q['t'][ex]-q['t'][f]>30000 or np.any(np.diff(q['t'][f:ex+1])>2000):continue
                k=(int(e[0]),b,s);meta=(f,ready,ex,cash)
                if k in endpoints:
                    if endpoints[k]!=meta:raise ValueError('conflicting teacher endpoints')
                else:
                    endpoints[k]=meta
                    signed=int(q['b'][ex])-int(q['a'][f])-2 if s==0 else int(q['b'][f])-int(q['a'][ex])-2
                    if signed!=cash:raise ValueError('native settlement cash mismatch')
                    if (-signed if b==2 else signed)<=0:continue
                    sq=q[:ex+1];sp=tuple(x[:len(sq)] for x in pre)
                    z,_=P9[b==2].events(sq,sp,np.array([f],'i4'),np.array([s],'i1'),np.array([ex],'i4'),True)
                    j=J10[b==2];a=j.pack(sq,z,-1,np.full(len(z['f']),len(endpoints)-1,'i4'));a['recorded']=np.full(len(z['f']),(-signed if b==2 else signed)/100.)
                    packets[k]=j.take(a,(a['recorded']>0)&a['known'])
                if k in packets and len(packets[k]['X']):keys.append(k)
            routes[repr((lane,role))]=sorted(set(keys))
    meta=dict(month=1,complete_month=bool(complete),cutoff_ms=int(q['t'][-1])+1,quote_count=len(q),quote_sha256=hashlib.sha256(memoryview(q)).hexdigest(),routes=routes,packets=[],fit_called=False,authority_changed=False)
    data={}
    for k,a in packets.items():
        if not len(a['X']):continue
        i=len(meta['packets']);meta['packets'].append(dict(identity=k,endpoint=endpoints[k],fields=list(a)))
        for name,v in a.items():data[f'{i}_{name}']=v
    data['meta']=np.asarray(json.dumps(meta));np.savez_compressed(path,**data)
    return dict(complete_month=bool(complete),candidate_paths=len(endpoints),positive_objective_paths=len(packets),teacher_paths=len(meta['packets']),teacher_rows=sum(len(a['X']) for a in packets.values()),recipient_origins=len(routes),populated_origins=sum(bool(k) for k in routes.values()),fit_called=False,authority_changed=False)


def load_january(path,key,expected_sha256,decision_month,decision_ms):
    if decision_month<=1:raise ValueError('January has no earlier native teacher')
    with Path(path).open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=expected_sha256:raise ValueError('January history checksum')
    with np.load(path,allow_pickle=False) as z:
        m=json.loads(str(z['meta']))
        if not m['complete_month'] or m['month']!=1 or m['cutoff_ms']>decision_ms:raise ValueError('complete earlier January teacher required')
        keys=set(map(tuple,m['routes'][repr(key)]));out=[]
        for i,p in enumerate(m['packets']):
            if tuple(p['identity']) in keys:out.append({k:ro(z[f'{i}_{k}']) for k in p['fields']})
    if out:return J10[False].cat(out)
    # Preserve the original zero-support fallback with the original schema.
    with np.load(pinned('teacher_1.npz'),allow_pickle=False) as reference:
        return {k:ro(reference[k][:0]) for k in reference.files}
