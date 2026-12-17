import os
os.environ['OMP_NUM_THREADS']='3';os.environ['OPENBLAS_NUM_THREADS']='1'
import sys,subprocess,zipfile,json
from pathlib import Path
import numpy as np,pandas as pd,lightgbm as lgb
P=Path(__file__).resolve().parent;R=P/'results';W=P/'work';Q=P.parent/'LN_FULL_RECONSTRUCTION';sys.path.insert(0,str(P.parent/'LN30_REMEDIATION'))
import research as old
DT=old.DT;DAY=old.DAY;F=170
EX=np.dtype([('t','<i8'),('f','<i8'),('flags','i1',(5,)),('old','i1'),('gate','<f4'),('p','<f4',(2,3)),('q','<f4',(2,))])
def ledger(m):
 p=next(P.parent.glob('R9_JAN_*OUTCOME*20261122.zip' if m==1 else 'R9_FEB_SEP_*OUTCOME*20261122.zip'))
 with zipfile.ZipFile(p) as z:
  n=next(n for n in z.namelist() if n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv') and (m==1 or f'2026-{m:02}/' in n));return pd.read_csv(z.open(n)).sort_values(['entry_time_msc','entry_quote_ordinal','original_row'])
def scan(m,ix):
 ids=W/f'ids{m:02}.bin';ix.astype('u4').tofile(ids);out=W/f'geom{m:02}.bin'
 with open(out,'wb') as f:subprocess.run([str(W/'quote_geometry'),str(Q/f'month{m:02}.bin'),str(ids)],stdout=f,check=True)
 ids.unlink();assert out.stat().st_size==len(ix)*F*4;return np.memmap(out,dtype='f4',mode='r',shape=(len(ix),F))
def prep(m):
 rng=np.random.default_rng(3101+m);q=np.memmap(Q/f'month{m:02}.bin',dtype=DT,mode='r');tq=q['t'];a=old.ref(m);d=ledger(m);assert np.array_equal(d.original_row,a[:,0]);k=a[:,1]-1;assert np.array_equal(tq[k],a[:,2]);p=np.maximum(k-1,0);ix=rng.integers(1,len(q),len(k));rows=[]
 for n,j,prev in [('target',k,p),('target_previous',p,np.maximum(p-1,0)),('uniform_quote',ix,ix-1)]:
  dr=q['b'][j]-q['b'][prev];da=q['a'][j]-q['a'][prev];ss=q['a'][j]-q['b'][j];ps=q['a'][prev]-q['b'][prev];dt=tq[j]-tq[prev];rows.append(dict(month=m,group=n,count=len(j),spread_mean=ss.mean(),spread_median=np.median(ss),spread_le_10=np.mean(ss<=10),spread_contract=np.mean(ss<ps),spread_expand=np.mean(ss>ps),gap_mean_ms=dt.mean(),median_gap_ms=np.median(dt),bid_only=np.mean((dr!=0)&(da==0)),ask_only=np.mean((dr==0)&(da!=0)),both_same=np.mean(dr==da),median_abs_bid_move=np.median(abs(dr)),median_abs_ask_move=np.median(abs(da))))
 pd.DataFrame(rows).to_csv(R/f'quote_audit{m:02}.csv',index=False)
 dct=dict(month=m,targets=len(a),shift_le1=float((abs(d.entry_shift_seconds)<=1).mean()),shift_le5=float((abs(d.entry_shift_seconds)<=5).mean()),shift_le15=float((abs(d.entry_shift_seconds)<=15).mean()),median_abs_shift_s=float(abs(d.entry_shift_seconds).median()),same_side_previous=float((d.side.values[1:]==d.side.values[:-1]).mean()),leg2=int((d.leg==2).sum()),first_phase_median=float((d[d.leg==1].entry_time_msc%60000/1000).median()),second_phase_median=float((d[d.leg==2].entry_time_msc%60000/1000).median()))
 (R/f'ledger_audit{m:02}.json').write_text(json.dumps(dct));
 if m<5:i,t,f=old.candidates(m,1000);b=None
 else:
  b=np.fromfile(P.parent/'LN29/work'/f'expert{m:02}.bin',EX);t=b['t'];f=b['f'];i=np.searchsorted(tq,t,side='right')-1;assert np.all(tq[i]==t)
 ys=[];dist=[]
 for sign in (1,-1):
  r=a[a[:,4]==sign,2];j=np.searchsorted(r,f);dd=np.minimum(abs(f-r[np.maximum(j-1,0)]),abs(f-r[np.minimum(j,len(r)-1)]));ys.append(dd<=1000);dist.append(dd)
 y=np.column_stack(ys);near=np.minimum(*dist);cal=old.cal(t,f);pr=np.where(y.any(1),.45,np.where(near<=5000,.12,.012 if m<5 else .12));sel=np.flatnonzero((~cal)&(rng.random(len(t))<pr));xx=scan(m,i if m>=5 else i[sel]);x=xx[sel] if m>=5 else np.asarray(xx);np.savez(W/f'train{m:02}.npz',x=x,y=y[sel],w=1/pr[sel]);
 if m>=5:np.savez(W/f'meta{m:02}.npz',t=t,f=f,ys=y,cal=cal,base=b['q'])
 else:del xx;(W/f'geom{m:02}.bin').unlink()
 print('prep',m,len(i),len(sel),dct,flush=True)
MODES={'short':np.r_[0:7,11:92,112:132],'full':np.arange(F),'no_grid':np.r_[0:7,11:162]}
def fit():
 X=[];Y=[];WS=[]
 for m in range(1,10):
  z=np.load(W/f'train{m:02}.npz');X.append(z['x']);Y.append(z['y']);WS.append(z['w']);
 x=np.concatenate(X);y=np.concatenate(Y);w=np.concatenate(WS);del X,Y,WS
 cfg=dict(objective='binary',learning_rate=.13,num_leaves=48,min_data_in_leaf=100,max_bin=31,num_threads=4,verbosity=-1,seed=31,lambda_l2=5,feature_fraction=.9,force_col_wise=True)
 for mode,cols in MODES.items():
  for side in range(2):
   model=lgb.train(cfg,lgb.Dataset(x[:,cols],label=y[:,side],weight=w),num_boost_round=40);model.save_model(str(R/f'{mode}{side}.txt'))
  print('fit',mode,len(x),len(cols),flush=True)
 for m in range(5,10):
  z=np.load(W/f'meta{m:02}.npz');n=len(z['t']);x=np.memmap(W/f'geom{m:02}.bin',dtype='f4',mode='r',shape=(n,F));out={}
  for mode,cols in MODES.items():out[mode]=np.column_stack([lgb.Booster(model_file=str(R/f'{mode}{side}.txt')).predict(x[:,cols],num_threads=4) for side in range(2)]).astype('f4')
  np.savez(W/f'pred{m:02}.npz',**out);print('score',m,n,flush=True)
def ev():
 from sklearn.metrics import roc_auc_score
 A=[];au=[];rows=[]
 for m in range(5,10):
  z=np.load(W/f'meta{m:02}.npz');a=old.ref(m);p=np.load(W/f'pred{m:02}.npz');t,f,cal,base,ys=[z[k] for k in ('t','f','cal','base','ys')];dd={k:p[k] for k in p.files};dd['base']=base
  for k,v in dd.items():au.append(dict(month=m,model=k,auc_buy=roc_auc_score(ys[cal,0],v[cal,0]),auc_sell=roc_auc_score(ys[cal,1],v[cal,1])))
  A.append((m,t,f,cal,a,dd))
 pd.DataFrame(au).to_csv(R/'auc.csv',index=False)
 qs={k:np.quantile(np.concatenate([d[k][c].ravel() for _,_,_,c,_,d in A]),.99) for k in A[0][-1]};cap=sum((a[:,2]//DAY%5==0).sum() for _,_,_,_,a,_ in A)
 for mode,weight in [('base',0),('short',1),('full',1),('no_grid',1),('full',.25),('full',.5),('no_grid',.25),('no_grid',.5)]:
  for cd in (500,1500,3000):
   vs=[(1-weight)*d['base']/qs['base']+weight*d[mode]/qs[mode] for _,_,_,_,_,d in A];lo=0;hi=max(v.max() for v in vs)
   for _ in range(20):
    th=(lo+hi)/2;n=sum(len(old.admit(t[c],v[c].max(1),th,cd)) for (_,t,f,c,a,d),v in zip(A,vs));lo,hi=(th,hi) if n>cap else (lo,th)
   for (m,t,f,c,a,d),v in zip(A,vs):
    j=old.admit(t,v.max(1),hi,cd);s=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');jcal=old.admit(t[c],v[c].max(1),hi,cd);ac=a[a[:,2]//DAY%5==0];matched=old.match(f[j],s[j],a);mc=old.match(f[c][jcal],s[c][jcal],ac);rows.append(dict(mode=mode,weight=weight,cooldown=cd,month=m,threshold=hi,reference=len(a),proposals=len(j),correct=int((matched>=0).sum()),cal_reference=len(ac),cal_proposals=len(jcal),cal_correct=int((mc>=0).sum())))
 df=pd.DataFrame(rows);df.to_csv(R/'ablation.csv',index=False);g=df.groupby(['mode','weight','cooldown'])[['reference','proposals','correct','cal_reference','cal_proposals','cal_correct']].sum();print(g.to_string(),flush=True)
 for mode in ('base','full','no_grid'):
  z=g.loc[mode].sort_values('cal_correct',ascending=False).iloc[0];w,cd=z.name;th=df[(df['mode']==mode)&(df.weight==w)&(df.cooldown==cd)].threshold.iloc[0]
  for m,t,f,c,a,d in A:
   v=(1-w)*d['base']/qs['base']+w*d[mode]/qs[mode];j=old.admit(t,v.max(1),th,cd);s=np.where(v[:,0]>=v[:,1],1,-1);mp=old.match(f[j],s[j],a);pd.DataFrame(dict(decision_time_msc=t[j],fill_time_msc=f[j],side=s[j],score=v[j].max(1),target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(R/f'{mode}_proposals{m:02}.csv.gz',index=False,compression='gzip')
 (R/'calibration.json').write_text(json.dumps(dict(scale={k:float(v) for k,v in qs.items()},cal_reference=int(cap))))
if __name__=='__main__':
 if sys.argv[1]=='prep':prep(int(sys.argv[2]))
 elif sys.argv[1]=='fit':fit()
 else:ev()
