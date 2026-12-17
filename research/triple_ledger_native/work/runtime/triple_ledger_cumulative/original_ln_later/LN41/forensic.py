from prepare import *
from sklearn.metrics import roc_auc_score
names=['displacement','efficiency','position','range','realized_vol','recovery','retrace','age_trough','age_peak','synchronized_pressure','terminal_run','revision_rate','arrival_rate','mean_spread']
def load(m):
 a=np.load(W/f'meta{m:02}.npy');x=np.memmap(W/f'x{m:02}.bin','f4','r',shape=(len(a),2,76));y=np.memmap(W/f'y{m:02}.bin',Y,'r',shape=(len(a),2));return a,x,y
def blocks(a,y):
 t=a[:,1];f=a[:,2];valid=(f-t<=2000)&(y['valid']==1).all(1);emb=(t%DAY>=120000)&(f%DAY<DAY-32000);b=t//DAY%5;return valid,valid&emb&(b>=2),valid&emb&(b==0),valid&emb&(b==1)
if __name__=='__main__':
 z=[];p=[]
 for m in range(1,10):
  a,x,y=load(m);good,fit,cal,diag=blocks(a,y)
  for name,s in [('ledger',np.where(a[:,5]==1,a[:,3],0)),('LN36',a[:,4]),('consensus',np.where(a[:,5]==0,a[:,3],0))]:
   for bn,b in [('fit',fit),('cal',cal),('diag',diag)]:
    ix=np.flatnonzero(b&(s!=0));ss=(s[ix]<0).astype(int);v=x[ix,ss];o=y[ix,ss];win=o['first'][:,1]==1;loss=o['first'][:,1]==-1
    p.append(dict(month=m,source=name,block=bn,n=len(ix),win=int(win.sum()),loss=int(loss.sum()),spread=float(v[:,70].mean()),spread50=int((v[:,70]>=.5).sum()),mfe=float(o['mfe'].mean()/100),mae=float(o['mae'].mean()/100)))
    z.append((name,bn,v,win,loss))
 rows=[]
 for name in ['ledger','LN36','consensus']:
  for bn in ['fit','cal','diag']:
   q=[r for r in z if r[0]==name and r[1]==bn];v=np.concatenate([r[2] for r in q]);w=np.concatenate([r[3] for r in q]);l=np.concatenate([r[4] for r in q]);
   for j in range(71):
    a=v[:,j];rows.append(dict(source=name,block=bn,horizon=[250,1000,3000,8000,30000][j//14] if j<70 else 0,feature=names[j%14] if j<70 else 'spread',n=len(a),mean_win=float(a[w].mean()),mean_loss=float(a[l].mean()),auc=roc_auc_score(w,a)))
 df=pd.DataFrame(rows);df.to_csv(R/'forensic.csv',index=False);pd.DataFrame(p).to_csv(R/'population.csv',index=False)
 print(df[(df.source=='LN36')&(df.block=='fit')].assign(strength=lambda x:abs(x.auc-.5)).nlargest(12,'strength').to_string(index=False));print(df[(df.source=='LN36')&(df.block=='diag')].assign(strength=lambda x:abs(x.auc-.5)).nlargest(8,'strength').to_string(index=False))
