"""Prior-month latency-specific value and high-value recovery heads; cached causal inputs."""
import sys,os,pathlib
os.environ.update(OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
D=pathlib.Path(__file__).resolve().parent; T=pathlib.Path('/tmp/plerci_next');sys.path.insert(0,str(D.parent/'plerci'))
import shock as S
import numpy as np,pandas as pd

def fit(m):
 p=T/f'next{m:02}.npz'; report=D/f'fit_{m:02}.csv'
 if p.exists() and report.exists():return
 a=S.stressdata(m);b=S.stressdata(m-1);A,_=S.wide(m,a);B,_=S.wide(m-1,b)
 q=S.qload(m);v=np.load(S.V/f'execution_{m-1:02}.npz');end=np.maximum.reduce([v[f'hft07_hft09_{l}'][:,4] for l in [0,250,1000]]);valid=b['valid'].astype(bool)&(end[b['i']]<q['t'][0]);excluded=int(b['valid'].sum()-valid.sum());w=S.budget(m-1)[0];a0=dict(np.load(S.T/f'shock{m:02}.npz'));assert np.array_equal(a0['j'],a['j']);pred=np.zeros((len(A),60),'f4');pred[:,:48]=a0['pred'][:,0];y=b['y'];c=y[:,:3];h=y[:,3:6];g=c-h;benefit=np.minimum(c,0)-np.minimum(h,0);regret=np.maximum(h-c,0)*(h>=5);gap=np.maximum(benefit,0)*(y[:,10,None]>0);rows=[]
 ids=b['i'][valid];wt=1/np.bincount(ids)[ids];wt*=len(wt)/wt.sum();X=B[valid];targets=[g+w*benefit,regret,gap,g];names=['utility','regret','gap_save','gain'];
 # Shared partition across latency heads: learn partitions on conditional economic utility and high-value regret.
 # Leaf averages preserve joint action statistics; no future features at inference.
 Y=np.column_stack(targets).astype('f4');Z=Y[valid];mu=np.average(Z,axis=0,weights=wt);pr=np.zeros((len(A),12),'f4');tabs={}
 for k,target in enumerate([targets[0].mean(1),targets[1].mean(1),targets[2].mean(1)]):
  model=S.lgb_fit(X,target[valid],wt,rounds=18);model.save_model(str(D/f'm{m:02}_partition{k}.txt'));lt=model.predict(X,pred_leaf=True,num_threads=3);le=model.predict(A,pred_leaf=True,num_threads=3)
  for j in range(lt.shape[1]):
   idx=lt[:,j].astype('i4');ix=le[:,j].astype('i4');nn=max(idx.max(),ix.max())+1;count=np.bincount(idx,weights=wt,minlength=nn);tab=np.column_stack([(np.bincount(idx,weights=wt*Z[:,z],minlength=nn)+20*mu[z])/(count+20) for z in range(12)]).astype('f4');pr+=tab[ix]/(3*lt.shape[1]);tabs[f'{k}_{j}']=tab
 np.savez_compressed(D/f'm{m:02}_leaves.npz',**tabs);pred[:,48:]=pr
 yy=a['y'];cc=yy[:,:3];hh=yy[:,3:6];gg=cc-hh;bb=np.minimum(cc,0)-np.minimum(hh,0);actual=np.column_stack([gg+w*bb,np.maximum(hh-cc,0)*(hh>=5),np.maximum(bb,0)*(yy[:,10,None]>0),gg]);sel=a['valid'].astype(bool)
 for ix,name in enumerate(names):
  for l in range(3):
   k=3*ix+l;p0=pr[sel,k];Y0=actual[sel,k];rows.append(dict(month=m,head=name,latency=[0,250,1000][l],train=int(valid.sum()),excluded_unmatured=excluded,validation=int(sel.sum()),mae=float(np.abs(p0-Y0).mean()),bias=float((p0-Y0).mean()),observed_mean=float(Y0.mean()),forecast_mean=float(p0.mean())))
 assert np.isfinite(pred).all();a0['pred']=pred[:,None];S.atomic(p,**a0);pd.DataFrame(rows).to_csv(report,index=False);print('DONE',m,len(A),excluded,flush=True)
if __name__=='__main__':
 for m in map(int,sys.argv[1:]):fit(m)
