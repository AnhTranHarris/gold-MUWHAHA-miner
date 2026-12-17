"""LN30 missing original free admission and A/B/C/D policy consumers.
Original scanners, frozen scores and selected thresholds; diagnostic authority only.
The original sequence/MIL/calibration/shadow variants require the separate V15F
source schedule and are NOT represented by these independent policy branches.
"""
from pathlib import Path
import json, os, subprocess, tempfile
import numpy as np
import pandas as pd
from ln26_29_connection import W,R,D,func,predict,run,js
from ln17_25_connection import LN1725Receiver

DT=np.dtype([('t','<i8'),('f','<i8'),('buy','<f4'),('sell','<f4')])
DAY=86400000

def build():
    for name in ('free_admit','fast','fast_struct'):
        out=W/('ln30_original_'+name)
        subprocess.run(['g++','-O2','-std=c++17',str(R/'LN30'/(name+'.cpp')),'-o',str(out)],check=True)

def decoder(root,t,f,p,threshold,cd):
    arr=np.empty(len(t),DT);arr['t']=t;arr['f']=f;arr['buy']=p[:,0];arr['sell']=p[:,1];path=root/'decoder.bin';arr.tofile(path)
    out=subprocess.check_output([str(W/'ln30_original_free_admit'),str(path),repr(float(threshold)),str(int(cd))]);rows=np.fromstring(out.decode().replace('\n',','),sep=',',dtype='i8').reshape(-1,3)
    return rows

class LN30AdmissionReceiver:
    def __init__(self,parent):
        self.parent=parent;self.q=parent.q;self.branches={};self.recipient_packets={};self.policies={}
    def connect(self):
        if any(not os.access(W/('ln30_original_'+n),os.X_OK) for n in ('free_admit','fast','fast_struct')):build()
        q=self.q;qt=q['t'];d=D('LN30');a,aq=self.parent.parent_expert
        free=pd.read_csv(d/'free_control.csv');assert free.threshold.nunique()==free.cooldown_ms.nunique()==1
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);q.tofile(root/'q.bin')
            self.branches['free']=(a['t'].copy(),a['f'].copy(),aq.copy(),np.column_stack([a['p'].reshape(len(a),6),aq]))
            self.policies['free']=decoder(root,a['t'],a['f'],aq,float(free.threshold.iloc[0]),int(free.cooldown_ms.iloc[0]))
            extra=func('LN30','role.py','extra',dict(DAY=DAY));feat=func('LN30','structural.py','feat',dict(extra=extra,F=155))
            for clock in (1000,500):
                ids=np.r_[0,np.flatnonzero(qt[1:]//clock!=qt[:-1]//clock)+1];t=qt[ids];idx=np.searchsorted(qt,t,'right');ok=idx<len(q);ids=ids[ok];t=t[ok];f=qt[idx[ok]];ids.astype('u4').tofile(root/'ids.bin')
                if clock==1000:
                    x=run('ln30_original_fast',[root/'q.bin',root/'ids.bin'],np.dtype('f4')).reshape(-1,155);xr=extra(x,t)
                    u=predict(d/'unique.lgb',x)[:,1:3];m=predict(d/'mass.lgb',x);di=predict(d/'direction.lgb',x);rp=predict(d/'role.lgb',xr)
                    entries={'a':(u,x),'b':(np.column_stack([m*di,m*(1-di)]),x),'c':(np.column_stack([rp[:,1]+rp[:,3],rp[:,2]+rp[:,4]]),xr)}
                else:
                    x=run('ln30_original_fast_struct',[root/'q.bin',root/'ids.bin'],np.dtype('f4')).reshape(-1,256);xr=feat(x,t);rp=predict(d/'structural.lgb',xr);entries={'d':(np.column_stack([rp[:,1]+rp[:,3],rp[:,2]+rp[:,4]]),xr)}
                for name,(p,xx) in entries.items():
                    cfg=js(d/f'selected_{name}_{clock}.json');assert len(p)==len(t)==len(xx)
                    # Original research.py admit sees float64 probabilities, not rounded float32 decoder values.
                    # Original scorer stores float32 before evaluate, hence preserve that cast here.
                    p=p.astype('f4');admit=func('LN30','research.py','admit',jit=True);ix=admit(t,p.max(1),cfg['threshold'],cfg['cooldown_ms']);side=np.where(p[:,0]>=p[:,1],1,-1)
                    self.branches[name]=(t,f,p,xx);self.policies[name]=np.column_stack([t[ix],f[ix],side[ix]])
        # Expose all independent branches to the same established six specialists and own/peer paths.
        # Reference policy proposals never become Actual trades, and no virtual cash changes balance.
        counts={n:0 for n in self.branches};known={n:0 for n in self.branches};front=self.parent.front
        for key,lane in self.parent.lanes.items():
            book,side=lane['source'];rows=[]
            for path in lane['paths']:
                cutoff=int(path['snapshots']['LN27']['candidate_fill_ms']);snap={}
                for name,(t,f,p,x) in self.branches.items():
                    j=np.searchsorted(t,cutoff,'left')-1
                    if j<0 or f[j]>cutoff:continue
                    prop=self.policies[name];k=np.searchsorted(prop[:,0],cutoff,'left')-1 if len(prop) else -1
                    admitted=bool(k>=0 and prop[k,0]==t[j] and prop[k,1]<=cutoff and prop[k,2]==(1 if side==0 else -1))
                    snap[name]={'decision_ms':int(t[j]),'candidate_fill_ms':int(f[j]),'features':x[j],'own_score':float(p[j,side]),'peer_score':float(p[j,1-side]),'reference_admission':admitted}
                    counts[name]+=1;known[name]+=int(admitted)
                if snap:rows.append(dict(identity=path['identity'],ready_ms=path['ready_ms'],signed_cash=path['signed_cash'],objective_cash=path['objective_cash'],snapshots=snap,reference_only=True))
            self.recipient_packets[key]={'source':(book,side),'paths':rows}
        return dict(branches={n:{'candidates':len(v[0]),'proposals':len(self.policies[n]),'recipient_deliveries':counts[n],'side_matched_admission_snapshots':known[n]} for n,v in self.branches.items()},recipient_origins=len(self.recipient_packets),recipient_lanes=len({k[0] for k in self.recipient_packets}),fit_called=False,authority_changed=False,missing_composite_dependency='R9_HYBRIDGATE_ENTRY_ONLY_V14_V15F_SOURCE_20261123.zip / V15_RESEARCH/V15F_INDEPENDENT_SOURCE_REPLAY.csv')
    def mature(self,key,cutoff_ms):
        return tuple(r for r in self.recipient_packets[key]['paths'] if r['ready_ms']<cutoff_ms)
if __name__=='__main__':build()
