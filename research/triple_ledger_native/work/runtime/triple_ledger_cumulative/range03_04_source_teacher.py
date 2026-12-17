"""Reconstruct original January R64 source and bind RANGE02–04 historical learners.
No calls to any fit, solve, calibration or promotion routine.
"""
import hashlib,json,zipfile,io,inspect,textwrap
from pathlib import Path
import numpy as np,pandas as pd
from range02_source_prior import data,january,source_arguments,PIN,JAN,JH
from range03_04_connection import W,D1,D3,D4,S,B,L1,CO,CF,M,U,H,CH,J,R1,ptr,gaps
from h04_pretraining import original_defs
from hft02_03_connection import DeferredCall
V11=Path('/mnt/data/AOVL30_v11_trajectory_opportunity_research.zip');V11_PIN='23cec6359ff3c58950f3db19a324bd8a4d327da7210016f4228293cb0bf76afe'
def reconstruct():
 p,z=data();q=january();t=np.ascontiguousarray(q['t']);gg=np.ascontiguousarray(gaps(q),'i4');f=z['f'];s=z['s'];n=len(f);assert hashlib.file_digest(V11.open('rb'),'sha256').hexdigest()==V11_PIN
 with zipfile.ZipFile(V11) as a:
  rows=np.load(io.BytesIO(a.read('AOVL30_v11/R55_balanced_actual.npz')))['rows'];rows=rows[rows['month']==1];assert np.array_equal(rows['entry_ordinal'],f) and np.array_equal(t[f-1],rows['decision_ms']) and np.array_equal(t[f],rows['entry_ms'])
 base=rows['side'];pop=rows['population'];assert not pop.any();v=np.load(W/'original_v12/path_decisions_0_1.npz');decode=lambda name:np.where(np.unpackbits(v[name+'_chosen'])[:int(v['native_n'])],np.unpackbits(v[name+'_sell'])[:int(v['native_n'])],-1).astype('i1');assert np.array_equal(decode('parent_native')[rows['candidate']],base);assert np.array_equal(decode('R64_exclusive_native')[rows['candidate']],s);v.close()
 src=original_defs(D1/'run.py',('source',),(),dict(np=np,pd=pd,zipfile=zipfile,B=JAN.parent))['source'];sf,ss,se,sv=src(1,q,gg);u=(sv>0)&(sf>0);sf,ss,sv=sf[u],ss[u],sv[u];uni,inv=np.unique(np.r_[f,sf],return_inverse=True);uni=np.ascontiguousarray(uni,'i4');fi,si=inv[:n],inv[n:];dc=np.zeros((len(uni),2,80),'f4');x=np.zeros((len(uni),60),'f4');g=np.zeros(len(uni),'i4');S.scan(ptr(q),len(q),ptr(uni),len(uni),ptr(dc),ptr(x),ptr(g));g0=g[fi].copy();g0[pop==0]=0;zg=np.stack([B(dc[fi],x[fi],g0,k) for k in (0,1)],1);sz=np.stack([B(dc[si],x[si],g[si],k) for k in (0,1)],1);a0=np.column_stack([uni-1,np.full(len(uni),-1,'i4')]).astype('i4');d=np.ascontiguousarray(uni-1,'i4');zero=np.zeros(len(uni),'i1');fast=np.zeros((len(uni),2,82),'f4');L1.features(ptr(q),len(q),ptr(d),ptr(zero),ptr(a0),len(uni),ptr(fast));fast=fast[:,0,4:]
 a=dict(f=f,s=s,base=base,g=g0,z=zg,sz=sz,fast=fast[fi],sfast=fast[si],ss=ss,sv=sv,st=t[sf-1],ts=t[f-1],time=t[f],maturity_ms=t[f]+32000,adv=np.zeros(n,'f4'),ref=z['y'][:,0,0],rk=z['k'][:,0,0],rq=z['req'][:,0,0])
 # Exact original grade over a contiguous quote clock; original formula unchanged.
 code=textwrap.dedent(inspect.getsource(R1['grade'])).replace("t=q['t'];","t=TIMES;");env=dict(R1,TIMES=t);exec(compile(code,'range03_source:contiguous-clock','exec'),env);grade=env['grade']
 def menus(ff,ai):
  ff=np.ascontiguousarray(ff,'i4');n0=len(ff);rr=[];yy=[];kk=[]
  for side in (0,1):
   ss=np.full(n0,side,'i1');anc=np.full((n0,2),-1,'i4');req=np.empty((n0,2,21),'i4');timer=np.zeros(n0,'i4');L1.requests(ptr(q),len(q),ptr(ff),ptr(ss),ptr(timer),n0,ptr(anc),ptr(req));req=req[:,0,ai];v=np.zeros((n0,len(ai),3),'i4');k=np.zeros_like(v,bool)
   for j in range(len(ai)):v[:,j],k[:,j],_,late=grade(q,gg,ff,ss,req[:,j]);assert not late.any()
   rr.append(req);yy.append(v);kk.append(k)
  return np.stack(rr,1),np.stack(yy,1),np.stack(kk,1)
 req,y,k=menus(f,U['AI']);a.update(req=req,y=y,k=k);a3=dict(a,y=y[:,:,0],k=k[:,:,0]);orig=json.loads((D3/'qa_1.json').read_text());assert (n,len(sf),int((g0==0).sum()))==(orig['n'],orig['teacher'],orig['native']);common=k.all((1,2,3))&a['rk'].all(1);assert common.sum()==json.loads((D3/'menu_qa_1.json').read_text())['known_common'];co=np.zeros((n,48),'f4');CO.cohort(ptr(q),ptr(gg),ptr(f),ptr(s),n,ptr(co));a['cohort']=co;assert int((co[:,24:32][:,[0,4]]>0).any(1).sum())==json.loads((D4/'cohort/cohort_qa_1.json').read_text())['recent_7s']
 calls=source_arguments(p,z);calls += [DeferredCall.bind(M['fit'],[a3],kind,prior_role='original-January-source') for kind in ('original','full')];calls += [DeferredCall.bind(U['fit'],[a],prior_role='original-January-source'),DeferredCall.bind(H['fit'],[a],prior_role='original-January-source'),DeferredCall.bind(CH['fit'],[a],prior_role='original-January-source')];conf={};ref=pd.read_csv(D4/'confirmation_qa_1.csv')
 for delay in J['DEL']:
  d=np.full(n,-1,'i4');f0=d.copy();xx=np.zeros((n,24),'f4');CF.observe(ptr(q),len(q),ptr(f),n,delay,ptr(d),ptr(f0),ptr(xx));valid=f0>=0;assert int(valid.sum())==int(ref.loc[ref.delay==delay,'entry_valid'].iloc[0]);r0=np.full((n,2,6),-26501,'i4');y0=np.zeros((n,2,6,3),'i4');k0=np.zeros_like(y0,bool);r0[valid],y0[valid],k0[valid]=menus(f0[valid],J['AI']);ca=dict(a,f=f0,d=d,x=xx,req=r0,y=y0,k=k0);calls.append(DeferredCall.bind(J['fit'],[ca],prior_role='original-January-source'));conf[str(delay)]=int(valid.sum())
 return dict(paths=n,source_positive_teacher=len(sf),known_common_menu=int(common.sum()),confirmation=conf,source_learner_bindings=len(calls),raw_sha=PIN,v11_sha=V11_PIN,fit_called=False),calls
if __name__=='__main__':
 receipt,calls=reconstruct();(W/'range03_04_source_teacher_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt,flush=True)
