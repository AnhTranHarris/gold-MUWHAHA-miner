import os,sys,json,hashlib,zipfile,subprocess
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.metrics import roc_auc_score
P=Path(__file__).resolve().parent;R=P/'results';W=Path('/tmp/ln38');U=Path('/tmp/ln35');ROOT=P.parent
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);A=np.dtype([('t','<i8'),('ord','<i8'),('fill','<i8'),('side','<i4'),('score','<f4')]);DAY=86400000
names=['return','efficiency','range_position','range','realized_vol','temporal_area','bid_ask_area','synchronized_share','spread_delta','arrival_rate'];hs=[250,1000,3000,8000,30000,120000];signed=[0,1,2,5,6]

def prepare():
 pins={};ledger={}
 for path in [*ROOT.glob('LN36/*.zip'),*ROOT.glob('LN37/*.zip')]:
  with zipfile.ZipFile(path) as z:
   man=json.loads(z.read('MANIFEST.json'));assert all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in man.items());pins[path.name]={'members':len(man),'sha':hashlib.sha256(path.read_bytes()).hexdigest()}
 for path in ROOT.glob('R9_*OUTCOME*.zip'):
  pins[path.name]={'sha':hashlib.sha256(path.read_bytes()).hexdigest()}
  with zipfile.ZipFile(path) as z:
   for n in z.namelist():
    if n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv'):
     d=pd.read_csv(z.open(n));m=pd.to_datetime(d.entry_time_msc.iloc[len(d)//2],unit='ms').month;ledger[m]=d
 assert len(ledger)==9
 rng=np.random.default_rng(3801)
 for m,d in sorted(ledger.items()):
  q=np.memmap(U/f'month{m:02}.bin',Q,'r');ix=d.entry_quote_ordinal.to_numpy('i8')-1
  for mode in ['entry','exit']:
   i=d[mode+'_quote_ordinal'].to_numpy('i8')-1;assert np.all(q['t'][i]==d[mode+'_time_msc']) and np.all(q['b'][i]==np.rint(d[mode+'_bid_usd']*100)) and np.all(q['a'][i]==np.rint(d[mode+'_ask_usd']*100))
  ds=[pd.DataFrame(dict(ord=ix-1,side=np.where(d.side=='BUY',1,-1),source='ledger',leg=d.leg))]
  for src in ['36','37']:
   a=np.fromfile(f'/tmp/ln{src}/ord{m:02}.bin',A);assert np.all(q['t'][a['ord']]==a['fill']);ds.append(pd.DataFrame(dict(ord=a['ord']-1,side=a['side'],source=src,leg=0)))
  t=np.fromfile(f'/tmp/ln36/query{m:02}.bin','i8');i=np.searchsorted(q['t'],rng.choice(t,len(d),replace=False),side='right')-1;ds.append(pd.DataFrame(dict(ord=i,side=rng.choice([-1,1],len(i)),source='random',leg=0)))
  f=pd.concat(ds,ignore_index=True);f=f[(f.ord>=0)&(f.ord<len(q)-1)].sort_values('ord',kind='stable');f['t']=q['t'][f.ord];f['fill']=q['t'][f.ord+1];f['spread']=(q['a'][f.ord]-q['b'][f.ord])/100;f['month']=m;f.to_csv(W/f'forensic{m:02}.csv',index=False);f.ord.to_numpy('i8').tofile(W/f'idx{m:02}.bin');print(m,len(f),flush=True)
 (R/'source_pins.json').write_text(json.dumps(pins,indent=2))
def analyze():
 fs=[];xx=[];yy=[]
 for m in range(1,10):
  f=pd.read_csv(W/f'forensic{m:02}.csv');x=np.fromfile(W/f'fx{m:02}.bin','f4').reshape(-1,60);y=np.fromfile(W/f'fy{m:02}.bin','f4').reshape(-1,2,8);assert len(f)==len(x)==len(y);v=y[np.arange(len(f)),(f.side<0).to_numpy('i4')];f['mark']=v[:,3]/100;f['bar']=v[:,5]/100;f['reward']=.6*f.mark+.4*f.bar;f['block']=(f.t//DAY)%5;f['session']=(f.t%DAY)//28800000;fs.append(f);xx.append(x);yy.append(y)
 f=pd.concat(fs,ignore_index=True);x=np.concatenate(xx);y=np.concatenate(yy);f['valid']=np.isfinite(f.reward)&(f.fill-f.t<=2000)&(f.t%DAY>=120000)&(f.fill%DAY<DAY-32000);f['positive']=f.reward>0;rows=[]
 # Forensics in fit blocks, separate diagnostic comparison; no future labels as features.
 for src in ['ledger','36','37','random']:
  for block in ['fit','diag']:
   mask=(f.source==src)&f.valid&((f.block>=2) if block=='fit' else (f.block==1));z=f.positive[mask].to_numpy();side=f.side[mask].to_numpy();a=x[mask].copy();a[:,[k*10+j for k in range(6) for j in signed]]*=side[:,None];
   for j in range(60):
    v=a[:,j];rows.append(dict(source=src,block=block,horizon=hs[j//10],feature=names[j%10],n=len(v),win=int(z.sum()),mean_win=float(v[z].mean()),mean_fail=float(v[~z].mean()),auc=roc_auc_score(z,v)))
 pd.DataFrame(rows).to_csv(R/'forensic.csv',index=False);g=f[f.valid].groupby(['source','block']).agg(n=('reward','size'),mean_reward=('reward','mean'),mean30=('mark','mean'),positive=('positive','mean'));g.to_csv(R/'forensic_population.csv');print(g.to_string());d=pd.DataFrame(rows);print(d[(d.source=='36')&(d.block=='fit')].assign(strength=lambda z:abs(z.auc-.5)).sort_values('strength',ascending=False).head(14).to_string(index=False))
if __name__=='__main__':{'prepare':prepare,'analyze':analyze}[sys.argv[1]]()
