import numpy as np,pandas as pd,torch,json,pathlib,sys
from fit import read,load
from grade import calc,main
P=pathlib.Path(__file__).parent

def fit_context():
 a=read([3,4]);m,mu,sd=load('teacher');p=[]
 with torch.no_grad():
  for j in range(0,len(a),4096):p.append(m(torch.from_numpy(np.clip((a['x'][j:j+4096]-mu)/sd,-8,8))).softmax(1).numpy()[:,1:].sum(1))
 p=np.concatenate(p);z=(a['t']//5000)%12;w=a['w'].astype(float);r=[]
 for k in range(12):
  ix=z==k;actual=np.average(a['y'][ix]>0,weights=w[ix]);pred=np.average(p[ix],weights=w[ix]);ratio=(actual/(1-actual))/(pred/(1-pred));r.append(dict(phase=k,actual=actual,pred=pred,ratio=ratio,correction=np.clip(ratio,.5,2.)))
 pd.DataFrame(r).to_csv(P/'phase_context_fit.csv',index=False);return np.array([q['correction'] for q in r],np.float32)

def apply(a,ratio,strength,k):
 p=a['p'][:,2*k:2*k+2].copy();any=p.sum(1);c=ratio[(a['t']//5000)%12]**strength;return p*(c/(1-any+c*any))[:,None]
def score(m,raw,names,ks,ratio):
 a=np.fromfile(P/raw,np.dtype([('t','<i8'),('fill','<i8'),('p','<f4',(len(names)*2,))]));t=a['fill'];target=np.loadtxt(P/f'prior/target_{m:02}.txt',dtype='i8');rows=[];sel={};opts=[('proto',1,0),('context25',1,.25),('context50',1,.5),('context100',1,1)] if m==5 else [('proto',0,0),('context25',0,.25),('context50',0,.5),('context100',0,1)]
 if m!=5:sel=json.loads((P/'selectedctx.json').read_text())
 for name,k,strength in opts:
  p=apply(a,ratio,strength,k)
  if m==5:
   cc=[]
   for h in np.unique(np.quantile(p.max(1),[.97,.98,.985,.99,.991,.992,.993,.994,.995,.996,.997,.998,.999])):
    for mode,fac in [(0,1),(1,1),(1,.9),(1,.7)]:
     r=calc(t,p,target,float(h),float(h*fac),mode);cc.append(dict(name=name,h=float(h),l=float(h*fac),mode=mode,ledger=len(target),**r))
   elig=[r for r in cc if .95*len(target)<=r['proposals']<=1.15*len(target)];sel[name]=max(elig,key=lambda r:(r['joint'],r['precision'])) if elig else min(cc,key=lambda r:abs(r['proposals']-len(target)));rows+=cc
  s=sel[name];r,ix,d,mp,mt=calc(t,p,target,s['h'],s['l'],s['mode'],True);print(m,name,r,flush=True)
  pd.DataFrame([dict(name=name,month=m,ledger=len(target),**r)]).to_csv(P/f'context{m:02}_{name}.csv',index=False)
 if m==5:pd.DataFrame(rows).to_csv(P/'calibrationctx.csv',index=False);(P/'selectedctx.json').write_text(json.dumps(sel,indent=2))
if __name__=='__main__':
 m=int(sys.argv[1]);ratio=fit_context() if m==5 else pd.read_csv(P/'phase_context_fit.csv').correction.to_numpy('f4');score(m,'score05.bin' if m==5 else f'score{m:02}.bin',['control','proto','contrast','hard'] if m==5 else ['proto'],None,ratio)
