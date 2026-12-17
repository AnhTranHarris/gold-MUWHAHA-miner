import os,sys,json,zipfile,hashlib,subprocess
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='2'
from pathlib import Path
import pandas as pd,numpy as np
P=Path(__file__).resolve().parent;R=P/'results';W=Path('/tmp/ln42');ROOT=P.parent;U=Path('/tmp/ln35');DAY=86400000
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);K=np.dtype([('ord','<i8'),('side','<i4')]);S=np.dtype([('x','<f4',(17,)),('mark','<i4'),('age','<i4'),('observed','<i4'),('peak','<i4'),('mae','<i4'),('ord','<i8')]);Y=np.dtype([('valid','<i4'),('best','<i4'),('mae','<i4'),('best_age','<i4'),('best_ord','<i8'),('first50','<i4'),('first100','<i4'),('stage',S,(11,))]);CLOCK=np.array([250,500,1000,3000,5000,8000,12000,16000,20000,24000,28000]);NAMES=['LN40','LN41','LN42_early','Ledger'];
def prepare():
 refs={};pins={}
 for p in sorted(ROOT.glob('R9_*OUTCOME*.zip')):
  pins[p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
  with zipfile.ZipFile(p) as z:
   for n in z.namelist():
    if n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv'):
     d=pd.read_csv(z.open(n));m=pd.to_datetime(d.entry_time_msc.iloc[len(d)//2],unit='ms').month;refs[m]=d
 assert sum(map(len,refs.values()))==272352
 (R/'ledger_pins.json').write_text(json.dumps(pins,indent=2));qa=[];rng=np.random.default_rng(42)
 for m in range(1,10):
  q=np.memmap(U/f'month{m:02}.bin',Q,'r');r=refs[m];sets=[];times=[]
  for name,p in [('LN40',ROOT/'LN41'/'results'/f'vote3_{m:02}.csv.gz'),('LN41',ROOT/'LN41'/'results'/f'clean_1.0_{m:02}.csv.gz'),('LN42_early',W/f'early100_{m:02}.csv.gz')]:
   d=pd.read_csv(p);k=np.empty(len(d),K);k['ord']=d.fill_quote_ordinal;k['side']=d.side;t=d.decision_time_msc.to_numpy('i8');assert np.array_equal(q['t'][k['ord']-1],t);assert np.array_equal(q['t'][k['ord']],d.fill_time_msc);sets.append(k);times.append(t)
  for l in ['entry','exit']:
   j=r[l+'_quote_ordinal'].to_numpy('i8')-1;assert np.array_equal(q['t'][j],r[l+'_time_msc']) and np.array_equal(q['b'][j],np.rint(r[l+'_bid_usd']*100)) and np.array_equal(q['a'][j],np.rint(r[l+'_ask_usd']*100))
  k=np.empty(len(r),K);k['ord']=r.entry_quote_ordinal.to_numpy('i8')-1;k['side']=np.where(r.side=='BUY',1,-1);sets.append(k);times.append(q['t'][k['ord']]);keys,inv=np.unique(np.concatenate(sets),return_inverse=True);keys.tofile(W/f'key{m:02}.bin');subprocess.run([str(W/'hold_scan'),str(U/f'month{m:02}.bin'),str(W/f'key{m:02}.bin'),str(W/f'hold{m:02}.bin')],check=True);y=np.memmap(W/f'hold{m:02}.bin',Y,'r');assert len(y)==len(keys)
  pos=0;maps={}
  for name,k,t in zip(NAMES,sets,times):
   maps[name]=inv[pos:pos+len(k)];maps[name+'_t']=t;pos+=len(k)
  np.savez(W/f'maps{m:02}.npz',**maps);g=np.flatnonzero(y['valid']==1);n=min(len(g),300)
  for j in rng.choice(g,n,replace=False):
   a=keys[j];i=int(a['ord']);s=int(a['side']);end=np.searchsorted(q['t'],q['t'][i]+30000,side='right');p=q[i+1:end];v=(p['b']-q['a'][i]) if s==1 else (q['b'][i]-p['a']);best=np.argmax(v);assert y[j]['best']==v[best] and y[j]['best_ord']==i+1+best
   for h,t in enumerate(CLOCK):
    u=max(i+1,np.searchsorted(q['t'],q['t'][i]+t,side='left'));st=y[j]['stage'][h];assert st['ord']==u and st['mark']==(q['b'][u]-q['a'][i] if s==1 else q['b'][i]-q['a'][u]);assert st['observed']==(q['b'][u-1]-q['a'][i] if s==1 else q['b'][i]-q['a'][u-1]);assert st['mae']==min(int(q['b'][i]-q['a'][i]),int(v[:u-i].min()))
  qa.append(dict(month=m,unique=len(keys),valid=int(len(g)),scalar_checks=n,ledger=len(r)));print(qa[-1],flush=True)
 (R/'hold_scan_qa.json').write_text(json.dumps(qa,indent=2))
def read(m):
 k=np.fromfile(W/f'key{m:02}.bin',K);y=np.memmap(W/f'hold{m:02}.bin',Y,'r');a=np.load(W/f'maps{m:02}.npz');q=np.memmap(U/f'month{m:02}.bin',Q,'r');return k,y,a,q

def train():
 # fit on union of actual controller opportunities, not reference-assisted histories
 XX=[];YY=[];fs=[]
 for m in range(1,10):
  k,y,a,q=read(m);i=np.unique(np.r_[a['LN40'],a['LN41']]);t=q['t'][k['ord'][i]];i=i[(t//DAY%5>=2)&(t%DAY>=122000)&(t%DAY<DAY-32000)&(y['valid'][i]==1)];z=y[i]['stage'];XX.append(z['x'].copy());YY.append(z['mark'].copy()/100.);fs.append(len(i))
 X=np.concatenate(XX);v=np.concatenate(YY);del XX,YY
 models={};print('hold fit paths',len(X),flush=True)
 # continuation value fitted backwards to realized later POLICY outcome, not oracle best exit
 # separately learn utility with mild loss penalty for survival; not applied to shadow ledger
 for name,risk in [('mean',0.),('survival',.35)]:
  utility=v-risk*np.maximum(-v,0);future=utility[:,-1].copy();co=np.zeros((10,17))
  for j in range(9,-1,-1):
   x=X[:,j].astype('f8');target=np.clip(future-utility[:,j],-8,8);lam=200.;pen=np.eye(17)*lam;pen[0,0]=0;co[j]=np.linalg.solve(x.T@x+pen,x.T@target);pred=x@co[j];future=np.where(pred>0,future,utility[:,j])
  models[name]=co.tolist()
 (R/'hold_coefficients.json').write_text(json.dumps(dict(clocks=CLOCK.tolist(),fit_paths=sum(fs),fit_months=fs,models=models),indent=2))
 for n,c in models.items():np.savetxt(R/f'{n}.coef',np.array(c),fmt='%.17g')

def decisions(y,name,co=None,margin=0.,trail=.0,loss=.0):
 s=y['stage'];n=len(y);ix=np.full(n,10,dtype='i4');seen=np.zeros(n,bool)
 for j in range(10):
  if name=='ridge':cl=s['x'][:,j].astype('f8')@co[j]<=margin
  elif name=='trail':cl=((s['peak'][:,j]>=25)&(s['peak'][:,j]-s['observed'][:,j]>=trail))|(s['observed'][:,j]<=-loss)
  elif name=='positive':cl=s['observed'][:,j]>=trail
  else:raise ValueError(name)
  act=cl&~seen;ix[act]=j;seen|=act
 return ix

def run():
 models=json.loads((R/'hold_coefficients.json').read_text())['models'];rows=[];forensics=[];selection={};oracle=[]
 for m in range(1,10):
  k,y,a,q=read(m)
  for n in NAMES:
   ii=a[n];t=a[n+'_t'];fill=q['t'][k['ord'][ii]];valid=(y['valid'][ii]==1)&(fill-t<=2000);emb=(t%DAY>=120000)&(fill%DAY<DAY-32000);z=y[ii];stage=z['stage'];idx=np.arange(len(z));pol={f'fixed_{CLOCK[j]}':np.full(len(z),j) for j in [2,3,4,5,7,10]}
   for mdl,co in models.items():
    for mar in [-.05,0.,.05]:pol[f'{mdl}_{mar}']=decisions(z,'ridge',np.array(co),mar)
   for tr,ls in [(25,100),(50,100),(50,200),(100,200)]:pol[f'trail_{tr}_{ls}']=decisions(z,'trail',trail=tr,loss=ls)
   for p in [25,50,100]:pol[f'positive_{p}']=decisions(z,'positive',trail=p)
   # clean entry pre-1,3,5 second forensic on these actual trade paths, including loss-only oracle
   for block,b in [('all',np.ones(len(z),bool)),('cal',emb&(t//DAY%5==0)),('diag',emb&(t//DAY%5==1))]:
    g=valid&b;best=z['best'][g];pbest=best>0;oracle.append(dict(month=m,source=n,block=block,entries=int(b.sum()),eligible=int(g.sum()),positive_oracle=int(pbest.sum()),negative_oracle=int((best<0).sum()),zero_oracle=int((best==0).sum()),sum_oracle=int(best.sum()),sum_best_age=int(z['best_age'][g].sum()),sum_mae=int(z['mae'][g].sum())))
    for j in [2,3,4,6,8,10]:
     f=stage[:,j];a0=(f['observed']>0)&g;a1=(f['observed']<=0)&g
     for tag,mask in [('positive_now',a0),('nonpositive_now',a1)]:
      forensics.append(dict(month=m,source=n,block=block,age=int(CLOCK[j]),state=tag,n=int(mask.sum()),sum_current=int(f['observed'][mask].sum()),sum_oracle=int(z['best'][mask].sum()),sum_28=int(stage['mark'][mask,10].sum()),sum_peak=int(f['peak'][mask].sum())))
    for name,ix in pol.items():
     p=stage[idx,ix];v=p['mark'][g];o=best;reg=o-v;assert (reg>=0).all();assert (p['age'][g]<=30000).all() and (p['age'][g]>=0).all();loss=o<=0;win=o>0;rows.append(dict(month=m,source=n,block=block,policy=name,entries=int(b.sum()),eligible=len(v),sum_exit=int(v.sum()),sum_oracle=int(o.sum()),sum_regret=int(reg.sum()),sum_age=int(p['age'][g].sum()),sum_mae=int(p['mae'][g].sum()),positive=int((v>0).sum()),loss100=int((v<=-100).sum()),loss200=int((v<=-200).sum()),exact=int((reg==0).sum()),within10=int((reg<=10).sum()),oracle_positive=int(win.sum()),sum_exit_oracle_positive=int(v[win].sum()),sum_oracle_positive=int(o[win].sum()),oracle_nonpositive=int(loss.sum()),sum_exit_oracle_nonpositive=int(v[loss].sum()),sum_oracle_nonpositive=int(o[loss].sum()),sum_regret_nonpositive=int(reg[loss].sum()),deadline_violation=int((p['age'][g]>30000).sum())))
   if n=='LN41':
    # save decisions after cal selection in second pass; only compact native outputs preserved
    pass
 df=pd.DataFrame(rows);df.to_csv(R/'hold_monthly.csv',index=False);g=df.groupby(['source','block','policy']).sum(numeric_only=True).drop(columns='month');N=g.eligible
 for k in ['exit','oracle','regret','mae']:g['mean_'+k]=g['sum_'+k]/N/100
 for k in ['positive','loss100','loss200','exact','within10']:g[k+'_pct']=100*g[k]/N
 g['mean_age_s']=g.sum_age/N/1000;g['aggregate_capture_positive']=g.sum_exit_oracle_positive/g.sum_oracle_positive;g['mean_regret_nonpositive']=g.sum_regret_nonpositive/g.oracle_nonpositive/100;g.to_csv(R/'hold_summary.csv');pd.DataFrame(oracle).to_csv(R/'oracle_monthly.csv',index=False);pd.DataFrame(forensics).to_csv(R/'hold_forensic.csv',index=False)
 p=g.loc[('LN41','cal')];name=p.mean_exit.idxmax();sname=p.loc[[x for x in p.index if x.startswith('survival')]].mean_exit.idxmax();print('cal selected',name,'survival',sname,flush=True);print(g.loc[('LN41','diag'),['eligible','mean_exit','mean_regret','positive_pct','loss100_pct','mean_age_s']].to_string(),flush=True);(R/'hold_selection.json').write_text(json.dumps({'max_cal_mean':name,'survival_cal_mean':sname},indent=2))
if __name__=='__main__':{'prepare':prepare,'train':train,'run':run}[sys.argv[1]]()
