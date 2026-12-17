import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
import pathlib,sys,ctypes as C,json,zipfile
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;B=D.parent;sys.path.insert(0,str(B/'H06R'));import research as h
P=C.c_void_p;lib=C.CDLL(str(D/'audit.so'));lib.audit.argtypes=[P,C.c_int,P,P,C.c_int,P,P];NA=-1000000000;ages=[1,3,5,10,15,25];configs=h.CONFIGS+[h.STRESS]
def replay(q,f,s):
 f=np.ascontiguousarray(f,dtype='i4');s=np.ascontiguousarray(s,dtype='i1');a=np.empty((len(f),22),'i4');b=np.empty((len(f),6,12),'i4');lib.audit(q.ctypes.data,len(q),f.ctypes.data,s.ctypes.data,len(f),a.ctypes.data,b.ctypes.data);return a,b

def stats(mask,a):
 x=a[mask];p=x[:,7]>0;t=x[:,5]>0;return dict(n=len(x),positive_peak=int(p.sum()),positive_terminal=int(t.sum()),terminal_net=int(x[:,5][x[:,5]!=NA].sum()),oracle_net=int(x[:,7][x[:,7]!=NA].sum()),never_positive=int((~p).sum()),peak_then_loss=int((p&~t).sum()),adverse50_before_profit=int(x[:,15].sum()),adverse100_before_profit=int(x[:,16].sum()),adverse200_before_profit=int(x[:,17].sum()),reloss=int((x[:,12]>0).sum()),run_ge1s=int((x[:,13]>=1000).sum()),first_profit_ms_sum=int(x[p,10].sum()),peak_ms_sum=int(x[x[:,8]!=NA,8].sum()),mfe_cents_sum=int(x[x[:,7]!=NA,7].sum()),mae_cents_sum=int(x[:,9].sum()))
def candle(q,j,w):
 end=q['t'][j]//w*w;lo=np.searchsorted(q['t'],end-w);hi=np.searchsorted(q['t'],end)-1;v=(hi>=lo)&(hi>=0)&(lo<len(q));lo=np.clip(lo,0,len(q)-1);hi=np.clip(hi,0,len(q)-1);body=(q['a'][hi]+q['b'][hi])-(q['a'][lo]+q['b'][lo]);return np.where(v,np.sign(body),0).astype('i1'),v

def main(m):
 q=h.raw(m);gap=np.zeros(len(q),'i4');gap[1:]=np.cumsum(np.diff(q['t'])>2000,dtype='i4');rows=[];lands=[];pol=[];contexts=[];censors=[];qa=0
 for c in ['source anchors']+configs:
  if c=='source anchors':
   f,s=h.source(m,q);p=next(B.glob('R9_JAN_COINEXX_HYPOTHETICAL*zip' if m==1 else 'R9_FEB_SEP_COINEXX*zip'))
   with zipfile.ZipFile(p) as z:
    fn=next(x for x in z.namelist() if x.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'months/2026-{m:02}/' in x));src=pd.read_csv(z.open(fn),usecols=['exit_quote_ordinal','exit_time_msc','exit_bid_usd','exit_ask_usd','aligned_net_usd'])
   ex=src.exit_quote_ordinal.to_numpy()-1;assert np.array_equal(q['t'][ex],src.exit_time_msc) and np.array_equal(q['b'][ex],np.rint(src.exit_bid_usd*100)) and np.array_equal(q['a'][ex],np.rint(src.exit_ask_usd*100));ref=src.aligned_net_usd.to_numpy()>0;rk=np.ones(len(f),bool)
  else:
   e=h.load_entries(m,c);f=e['fill_ordinal'];s=e['side'];assert np.array_equal(q['t'][f],e['fill_ms']) and np.array_equal(q['b'][f],e['fill_bid_cents']) and np.array_equal(q['a'][f],e['fill_ask_cents']);
   with np.load(B/'H06R2'/f'decisions_{m}.npz') as d:rr=d[c+'_reference'];rv,rk,ex=h.grade(q,gap,f,s,rr)
   ref=rv>0
  a,l=replay(q,f,s);strict=a[:,0]==1
  for j in np.random.default_rng(900+m).choice(len(f),min(150,len(f)),False):
   u=f[j];e=u+int(a[j,1]);p=q[u:e+1];mk=q['b'][u]-p['a']-2 if s[j] else p['b']-q['a'][u]-2;assert a[j,9]==mk.min();assert a[j,7]==(mk[2:].max() if len(mk)>2 else NA);assert np.all(np.diff(p['t'])<=2000);qa+=1
  for side in [-1,0,1]:
   ss=(s==side) if side>=0 else np.ones(len(f),bool)
   for cohort,mask in [('all_strict',strict),('reference_win',strict&rk&ref),('reference_loss',strict&rk&~ref),('reference_unknown',strict&~rk)]:rows.append(dict(month=m,config=c,side=side,cohort=cohort,**stats(mask&ss,a)))
  for reason in [0,1,2]:
   x=~strict&(a[:,4]==reason);censors.append(dict(month=m,config=c,reason=reason,n=int(x.sum()),ref_known=int((x&rk).sum()),ref_unknown=int((x&~rk).sum())))
  for k,age in enumerate(ages):
   v=l[:,k];valid=strict&(v[:,11]!=NA);state=v[:,3];now=v[:,7];future=v[:,8];cl=v[:,11]
   for side in [-1,0,1]:
    ss=(s==side) if side>=0 else np.ones(len(f),bool)
    for st in [0,1,2]:
     for outcome,om in [('all',np.ones(len(f),bool)),('reference_win',rk&ref),('reference_loss',rk&~ref)]:
      x=valid&ss&(state==st)&om;classes=np.bincount(cl[x],minlength=4);lands.append(dict(month=m,config=c,age_s=age,side=side,state=st,cohort=outcome,n=int(x.sum()),none=int(classes[0]),transient=int(classes[1]),limited=int(classes[2]),expanding=int(classes[3]),future_profit=int((x&(future>0)).sum()),future_better_cost=int((x&(future>=now+a[:,3])).sum()),future_worse_cost=int((x&(v[:,9]<=now-a[:,3])).sum()),future_increment_cents=int((future[x]-now[x]).sum())))
   if age==5:
    j=np.clip(f+np.maximum(v[:,0],0),0,len(q)-1);sg=1-2*s;cs=[];vv=[]
    for w in (1000,5000,15000):
     body,ok=candle(q,j,w);cs.append(body*sg);vv.append(ok)
    vote=np.sum(cs,axis=0);cover=np.logical_and.reduce(vv);spread=np.sign(v[:,6]-a[:,19]);adverse=(v[:,4]<=-100).astype('i1')
    for st in (0,1,2):
     for cv in (-1,0,1):
      for sp in (-1,0,1):
       for adv in (0,1):
        x=valid&cover&(state==st)&(np.sign(vote)==cv)&(spread==sp)&(adverse==adv);contexts.append(dict(month=m,config=c,state=st,candle_vote=cv,spread_change=sp,adverse1=adv,n=int(x.sum()),future_profit=int((x&(future>0)).sum()),expanding=int((x&(cl==3)).sum()),future_better_cost=int((x&(future>=now+a[:,3])).sum()),future_worse_cost=int((x&(v[:,9]<=now-a[:,3])).sum())))
  if c!='source anchors':
   for cycle,folder in enumerate(['H06R','H06R2','H06R3'],1):
    with np.load(B/folder/f'decisions_{m}.npz') as d:
     for key in d.files:
      if not key.startswith(c+'_') or ('route' in key and 'router_' not in key):continue
      req=d[key];
      if req.dtype.itemsize<2:continue
      for lat in (0,250):
       v,k,ex=h.grade(q,gap,f,s,req,lat);bv,bk,bex=h.grade(q,gap,f,s,rr,lat);common=k&bk;changed=req!=rr;early=common&changed&(ex<bex);late=common&changed&(ex>bex);loss=k&(v<=0);win=k&(v>0);after_peak=strict&(a[:,7]>0)&(f+a[:,18]>ex);before_peak=strict&(a[:,7]>0)&(f+a[:,18]<=ex);pol.append(dict(month=m,config=c,cycle=cycle,policy=key[len(c)+1:],latency=lat,n=len(f),known=int(k.sum()),wins=int(win.sum()),net_cents=int(v[k].sum()),common=int(common.sum()),delta_cents=int((v[common]-bv[common]).sum()),lost_known=int((bk&~k).sum()),new_known=int((~bk&k).sum()),early=int(early.sum()),early_delta=int((v[early]-bv[early]).sum()),early_win_to_loss=int((early&(bv>0)&(v<=0)).sum()),early_loss_to_win=int((early&(bv<=0)&(v>0)).sum()),late=int(late.sum()),late_delta=int((v[late]-bv[late]).sum()),loss_peak_after=int((loss&after_peak).sum()),loss_peak_before=int((loss&before_peak).sum()),loss_never_positive=int((loss&strict&(a[:,7]<=0)).sum()),strict_loss=int((loss&strict).sum()),strict_win=int((win&strict).sum()),strict_oracle_gap=int((a[k&strict,7]-v[k&strict]).sum())))
  print(m,c,len(f),int(strict.sum()),flush=True)
 for name,ls in [('paths',rows),('landmarks',lands),('context',contexts),('policy',pol),('censor',censors)]:pd.DataFrame(ls).to_csv(D/f'{name}_{m}.csv',index=False)
 (D/f'complete_{m}.json').write_text(json.dumps({'month':m,'sample_path_QA':qa,'raw_sha256':h.sha(h.RAW/f'month{m:02}.bin'),'files':{f'{name}_{m}.csv':h.sha(D/f'{name}_{m}.csv') for name in ['paths','landmarks','context','policy','censor']}},indent=2))
if __name__=='__main__':main(int(sys.argv[1]))
