"""Rebuild only derived inference caches from exact archived serialized heads; never fit."""
import pathlib,sys,os
os.environ.update(OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
D=pathlib.Path(__file__).resolve().parent
for p in ['plerci','plerci_next','plerci_seq','plerci_capital']:sys.path.insert(0,str(D/p))
import shock as S
import atlas_sequence as AS
from fit_capital import cadence
import numpy as np, lightgbm as lgb

def predict(path,X,leaf=False):return lgb.Booster(model_file=str(path)).predict(X,pred_leaf=leaf,num_threads=2)
def month(m):
 P=pathlib.Path('/tmp/plerci_next');T=pathlib.Path('/tmp/plerci_seq');C=pathlib.Path('/tmp/plerci_capital');a=S.stressdata(m); A,_=S.wide(m,a); N=len(A);print('FEATURES',m,N,flush=True)
 if not (P/f'next{m:02}.npz').exists():
  p=np.zeros((N,60),'f4')
  for r in range(4):
   for s in range(2):
    te=(S.role(a['typ'])==r)&(a['x'][:,16]==s);Z=A[te];b=D/'plerci'/f'shock_m{m:02}_r{r}_s{s}'
    for i in range(2):p[te,i]=predict(str(b)+f'_head{i}.txt',Z).astype('f4')
    le=predict(str(b)+'_partition.txt',Z,True);tab=dict(np.load(str(b)+'_leaf.npz'));pr=np.zeros((len(Z),46),'f4')
    for k in range(le.shape[1]):pr+=tab[str(k)][le[:,k].astype('i4')]/le.shape[1]
    p[te,2:48]=pr
  tab=dict(np.load(D/'plerci_next'/f'm{m:02}_leaves.npz'));pr=np.zeros((N,12),'f4')
  for k in range(3):
   le=predict(D/'plerci_next'/f'm{m:02}_partition{k}.txt',A,True)
   for j in range(le.shape[1]):pr+=tab[f'{k}_{j}'][le[:,j].astype('i4')]/(3*le.shape[1])
  p[:,48:]=pr;cal=S.pd.read_csv(D/'plerci'/f'shock_cal_{m:02}.csv');rate=S.budget(m-1)[1];S.atomic(P/f'next{m:02}.npz',off=a['off'],j=a['j'],typ=a['typ'],pred=p[:,None],prior_mean=np.array(rate),loss_weight=np.array(cal.loss_weight.iloc[0]),buffer=np.array(cal.capital_buffer.iloc[0]),gap_buffer=np.array(cal.gap_buffer.iloc[0]));print('RESIDUAL RESTORED',m,flush=True)
 if not (T/f'forecast{m:02}.npz').exists():
  seq=AS.load(m);A=np.ascontiguousarray(np.column_stack([A,seq['x']]),'f4');probs=np.zeros((N,16),'f4');branch={0:np.ones(N,'f4')}
  for d in range(3):
   model=lgb.Booster(model_file=str(D/'plerci_seq'/f'm{m:02}_transition{d}.txt'));nxt={}
   for c,p in branch.items():
    Z=np.column_stack([A,np.full(N,c,'f4')]);r=model.predict(Z,num_threads=2).astype('f4');probs[:,c]=p*r[:,0]
    if d==0:probs[:,15]=p*r[:,3]
    for k in (0,1):
     child=c*2+1+k
     if d==2:probs[:,child]=p*r[:,k+1]
     else:nxt[child]=p*r[:,k+1]
   branch=nxt
  assert np.max(abs(probs.sum(1)-1))<1e-5
  orig=np.load(P/f'next{m:02}.npz')['pred'][:,0];out={'prob':probs,'j':a['j']}
  for kind in ['direct','joint']:
   if not (D/'plerci_seq'/f'm{m:02}_{kind}_head0.txt').exists():continue
   Z=A if kind=='direct' else np.column_stack([A,probs]);pred=[predict(D/'plerci_seq'/f'm{m:02}_{kind}_head{k}.txt',Z).astype('f4') for k in range(3)];p=orig.copy();p[:,:2]=np.column_stack(pred[:2]);
   if kind=='joint':p[:,51:54]=np.maximum(0,np.maximum(0,pred[2])[:,None]+orig[:,51:54]-orig[:,51:54].mean(1)[:,None])
   out[kind]=p[:,[0,1,51,52,53]].copy()
  S.atomic(T/f'forecast{m:02}.npz',**out);print('SEQUENCE RESTORED',m,flush=True)
 if not (C/f'pred_entry_{m:02}.npz').exists():
  q=S.qload(m);v=np.load(S.V/f'execution_{m:02}.npz');f=v['fill_ordinal'];side=v['correct_side'];X=cadence(q,np.maximum(f-1,0),side);pred=np.column_stack([predict(D/'plerci_capital'/f'entry_{m:02}_{s}.txt',X) for s in ['u0','u1','u2','u3','gap']]).astype('f4');S.atomic(C/f'pred_entry_{m:02}.npz',pred=pred);print('ADMISSION RESTORED',m,flush=True)
if __name__=='__main__':month(int(sys.argv[1]))
