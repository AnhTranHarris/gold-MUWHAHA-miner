"""Recover RANGE01 exact original January fit/teacher/progression arguments.
All original fitting, calibration and promotion routines remain uncalled.
"""
import json,textwrap,zipfile
from inspect import getsource
import numpy as np,pandas as pd,joblib
from range01_native_connection import W,D,L,R,M,T,G,A,ptr
from range02_source_prior import january,JAN,JH,PIN,sha,freeze
from h04_pretraining import original_defs
from hft02_03_connection import DeferredCall
from h06r_cycles123_connection import gaps

def build():
    q=january();assert sha(JAN)==JH;t=np.ascontiguousarray(q['t']);g=gaps(q);e=freeze.load_entries(1,'R64 balanced');f=np.ascontiguousarray(e['fill_ordinal'],'i4');s=np.ascontiguousarray(e['side'],'i1');assert np.array_equal(t[f],e['fill_ms']) and np.array_equal(q['b'][f],e['fill_bid_cents']) and np.array_equal(q['a'][f],e['fill_ask_cents'])
    name='R64 balanced';r=np.load(W/'original_h06r_cycle4c/decisions_1.npz')[name].astype('i4')
    for folder,key in [('original_h06r_cycle4p/H06R4S',name+'_ledger_race_profit'),('original_h06r_cycle4u_4x/H06R4X',name+'_ledger_profit')]:
        with np.load(W/folder/'changes_1.npz') as a:
            if key+'_index' in a:r[a[key+'_index']]=a[key+'_request']
    n=len(f);anc=np.full((n,2),-1,'i4');req=np.empty((n,2,A),'i4');L.requests(ptr(q),len(q),ptr(f),ptr(s),ptr(r),n,ptr(anc),ptr(req))
    source=original_defs(D/'run.py',('source',),(),dict(np=np,pd=pd,zipfile=zipfile,B=JAN.parent))['source'];sf,ss,se,sv=source(1,q,g);sa=np.full((len(sf),2),-1,'i4');sa[:,0]=sf;a=np.searchsorted(t,t[sf]+500);u=(a<se)&(a<len(q));sa[u,1]=a[u];ff=np.concatenate([f,sf]);sd=np.concatenate([s,ss]);aa=np.concatenate([anc,sa]);xx=np.zeros((len(ff),2,82),'f4');L.features(ptr(q),len(q),ptr(ff),ptr(sd),ptr(aa),len(ff),ptr(xx));assert np.isfinite(xx).all()
    y=np.zeros((n,2,A,3),'i4');k=np.zeros_like(y,bool);src=textwrap.dedent(getsource(R['grade'])).replace("t=q['t'];",'t=TIMES;');env=dict(R,TIMES=t);exec(compile(src,'range01:contiguous-clock','exec'),env);grade=env['grade']
    for j in range(2):
        for a in range(A):y[:,j,a],k[:,j,a],_,_=grade(q,g,f,s,req[:,j,a])
    z=dict(f=f,s=s,ts=t[f],anc=anc,req=req,x=xx[:n],y=y,k=k,sx=xx[n:],ss=ss,sv=sv,sa=sa,sts=t[sf]);qa=json.loads((D/'qa_1.json').read_text());assert (n,len(sf),k[:,0,0].sum(0).tolist())==(qa['n'],qa['source'],qa['known'])
    hist=pd.read_csv(D/'score_1.csv');hist=hist[(hist.policy=='strict')&(hist['pop']=='full')].sort_values('lat');assert np.array_equal((y[:,0,0]*k[:,0,0]).sum(0),hist.cash) and np.array_equal(k[:,0,0].sum(0),hist.known)
    days=np.unique(z['ts']//86400000);c1=int(days[max(1,int(.35*len(days)))])*86400000;c2=int(days[max(2,int(.70*len(days)))])*86400000;cut=float(np.median(z['x'][:,0,36]));tc,models,gate=joblib.load(D/'model_2.joblib');calls=[DeferredCall.bind(M['teacher'],z,c1,prior_role='original-source-January'),DeferredCall.bind(M['fitmodel'],z,tc,c1,c2,prior_role='original-source-frozen-teacher'),DeferredCall.bind(M['pick'],z,tc,models,c2,prior_role='original-source-frozen-model'),DeferredCall.bind(G['priorfit'],z,cut,prior_role='original-source-January'),DeferredCall.bind(T['fit'],z,q,cut,prior_role='original-source-January')]
    return dict(paths=n,source_rows=len(sf),positive_source_rows=int((sv>0).sum()),known_baseline=qa['known'],known_target_labels=int(k.sum()),source_bindings=len(calls),cut1=c1,cut2=c2,raw_sha=PIN,source_sha=JH,fit_called=False,baseline_cash_verified=True,baseline_cash_cents=hist.cash.astype(int).tolist()),calls
if __name__=='__main__':
    r,calls=build();print(r,flush=True);(W/'range01_teacher_source_receipt.json').write_text(json.dumps(r,indent=2)+'\n')
