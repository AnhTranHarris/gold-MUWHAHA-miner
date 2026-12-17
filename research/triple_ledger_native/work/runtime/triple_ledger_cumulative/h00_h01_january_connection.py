"""Original H00/H01 January teacher-only handoff to the native learner.

Use the same genuine recipient/teacher lanes already emitted by the ordinary
native book observer. No January model, new labels, fit or trading authority.
"""
from types import SimpleNamespace
import numpy as np
from h00_h01_lifecycle_connection import LifecycleReceiver

def january_front(q, lanes, cutoff):
    # The original LifecycleReceiver uses an exclusive received frontier.
    records=[]; by_identity={}; routes=[]
    for lane, rows in lanes.items():
        lane=tuple(map(int,lane))
        for role,field in (('own',4),('peer',5)):
            if role=='peer' and lane[2]<0:
                continue
            teacher=lane[:2] if role=='own' else lane[2:]
            paths=[]
            for row in rows:
                ev=row[field];b,s=map(int,ev[4:6]);i,f,ready,ex,cash=map(int,(ev[0],ev[1],ev[8],ev[10],ev[9]))
                if (b,s)!=teacher:
                    raise ValueError('H01 native teacher identity')
                if not 0<=f<ex<=ready<cutoff:
                    continue
                # Same received frontier as the inherited H06R4HI native
                # lifecycle adapter. Actual exit remains its observed endpoint.
                ready=max(ready,ex,int(np.searchsorted(q['t'][:cutoff],int(q['t'][f])+32000,side='right')))
                if ready>=cutoff:
                    continue
                # A genuine observed settlement or matured virtual endpoint is
                # retained; missing endpoint is not invented as zero cash.
                if not f<ex<ready:
                    continue
                signed=int(q['b'][ex])-int(q['a'][f])-2 if s==0 else int(q['b'][f])-int(q['a'][ex])-2
                if signed!=cash:
                    raise ValueError('H01 native endpoint mismatch')
                key=(i,b,s)
                r=dict(identity=list(key),book=b,side=s,fill=f,ready=ready,exit=ex,cash=cash)
                if key in by_identity:
                    j=by_identity[key]
                    if records[j]!=r:
                        raise ValueError('H01 conflicting native path')
                else:
                    j=len(records);records.append(r);by_identity[key]=j
                paths.append(j)
            routes.append(dict(key=repr((lane,role)),teacher=list(teacher),paths=sorted(set(paths))))
    return SimpleNamespace(q=q[:cutoff],month=1,cutoff=cutoff,records=records,lane_map=routes)

def connect_january(q, lanes, cutoff, complete, path):
    receiver=LifecycleReceiver(january_front(q,lanes,cutoff),complete)
    receipt=receiver.connect()
    if receiver.models or receiver.selective_models:
        raise ValueError('January H01 must remain untrained')
    receipt.update(receiver.publish(path),complete_native_month=bool(complete),january_original_cold_start=True,fit_called=False,authority_changed=False)
    return receiver,receipt
