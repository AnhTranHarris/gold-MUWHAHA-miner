"""Final integrity, independent native regrade, causal prefix and offline execution bridge."""
from refine import *
from copy import copy
import subprocess
cfgs=json.loads((R/'credit_selected.json').read_text());native=[];grades=[];prefix=[];featureqa=[]
for m in M:
 c=ExpertMonth(m);b=c.deep;ids=np.arange(0,len(c.keep),max(1,len(c.keep)//2000));k0=int(ids[len(ids)//2]);i0=int(c.keep[k0]);tmax=int(c.t[i0]);ii=np.arange(max(0,k0-1000),k0+1);z=copy(c);z.c=copy(c.c);z.c.b=c.c.b[:i0+1];z.c.f=c.c.f[:i0+1];z.c.raw=[(bb[:np.searchsorted(bb['t'],tmax,side='right')],kk,hh,cc) for bb,kk,hh,cc in c.c.raw];kp=np.searchsorted(c.c.pt,tmax,side='right');z.c.pt=c.c.pt[:kp];z.c.pd=c.c.pd[:kp];z.c.auth=c.c.auth[:kp];z.b=c.b[:i0+1];z.t=z.b['t'];z.f=z.b['fill'];z.g=c.g[:i0+1];z.flags=c.flags[:i0+1];z.old=c.old[:i0+1];z.ages=[t[t<=tmax] for t in c.ages];z.sides=[ss[:len(t)] for ss,t in zip(c.sides,z.ages)];z.keep=c.keep[:k0+1];z.deep=c.deep[:k0+1];ko=np.searchsorted(c.oi,i0,side='right');z.oi=c.oi[:ko];z.o=c.o[:ko];z.r=c.r[:ko];z.pu=c.pu[:i0+1];kp=np.searchsorted(c.pt,tmax,side='right');z.pt=c.pt[:kp];z.puv=c.puv[:kp];
 for s in SIDES:assert np.array_equal(c.ex(ii,s),z.ex(ii,s))
 featureqa.append(dict(month=m,rows=2*len(ii)))
 for source,pref in [('expert',''),('alt','alt_')]:
  b=np.fromfile(W/f'{source}{m:02}.bin',DD);a,leg=target(m);t=b['t'].copy();flags=b['flags'].copy();old=b['old'].copy();q=b['q'].copy();sub=np.ascontiguousarray(b['p'][:,:,2]);
  for name,cfg in cfgs.items():
   args=[cfg[k] for k in ['pcut','ncut','acut','cd','cap','boost','maxage']];i,d,ch=credit_admit(t,flags,old,q,sub,*args);p=pd.read_csv(R/f'{pref}{name}_{m:02}.csv.gz');assert np.array_equal(p.decision_time_msc,t[i]) and np.array_equal(p.side,d) and np.array_equal(p.channel,ch);assert np.all(np.arange(1,len(i)+1)<=np.cumsum(flags[:,0]!=0)[i]);assert len(i)<=int((flags[:,0]!=0).sum());
   inp=np.empty(len(b),dtype=[('t','<i8'),('flag','i1'),('old','i1'),('q','<f4',(2,)),('sub','<f4',(2,))]);inp['t']=t;inp['flag']=flags[:,0];inp['old']=old;inp['q']=q;inp['sub']=sub;raw=subprocess.check_output([str(W/'credit'),*map(str,args)],input=inp.tobytes());out=np.frombuffer(raw,dtype=[('i','<i4'),('s','i1'),('ch','i1')]);assert np.array_equal(i,out['i']) and np.array_equal(d,out['s']) and np.array_equal(ch,out['ch']);native.append(dict(policy=pref+name,month=m,decisions=len(i)));k=min(30001,len(t));i0,d0,c0=credit_admit(t[:k],flags[:k],old[:k],q[:k],sub[:k],*args);assert np.array_equal(i0,i[i<k]) and np.array_equal(d0,d[i<k]) and np.array_equal(c0,ch[i<k]);prefix.append(dict(policy=pref+name,month=m,candidates=k,decisions=len(i0)))
   dest=W/'grade_input.txt';p[['fill_time_msc','side','target_id']].to_csv(dest,sep=' ',index=False,header=False);st=subprocess.check_output([str(W/'grade'),str(P.parent/'LN_FULL_RECONSTRUCTION'/f'target{m:02}.txt'),str(dest)]).decode().strip();grades.append(dict(policy=pref+name,month=m,receipt=st))
 print('final native QA',m,featureqa[-1],flush=True)
(R/'credit_qa.json').write_text(json.dumps(dict(native=native,independent_grade=grades,prefix=prefix,expert_feature_prefix=featureqa,capacity_invariant='all admitted cumulative counts <= observed parent proposal count'),indent=2));print('native decisions',sum(a['decisions'] for a in native),'policy-month regrades',len(grades),flush=True)
