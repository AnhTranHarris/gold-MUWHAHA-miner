import glob,zipfile,hashlib,io,subprocess,sys
from pathlib import Path
import numpy as np,pandas as pd
O=Path(__file__).resolve().parent; Z={v:zipfile.ZipFile(next(p for p in glob.glob(f'/mnt/data/AOVL30_v{v}_*.zip') if 'training_samples' not in p)) for v in (16,17,18,19,21)}
def read(v,n):return Z[v].read(f'AOVL30_v{v}/'+n)
def npz(v,n):return np.load(io.BytesIO(read(v,n)))
def csv(v,n):return pd.read_csv(io.BytesIO(read(v,n)))
def verify():
 lines=[]
 for v,z in Z.items():
  man=read(v,'SHA256SUMS').decode().splitlines()
  for l in man:
   h,n=l.split(maxsplit=1);assert hashlib.sha256(read(v,n.removeprefix('./'))).hexdigest()==h,(v,n)
  lines.append(dict(version=v,verified_members=len(man),archive_sha256=hashlib.file_digest(open(z.filename,'rb'),'sha256').hexdigest()))
  print('archive',v,len(man),flush=True)
 pd.DataFrame(lines).to_csv(O/'archive_receipt.csv',index=False)
 for name in ['RAW_QUOTES.sha256','RECOVERED.sha256']:
  lines=read(21,name).decode().splitlines();rec=[]
  for l in lines:
   h,n=l.split(maxsplit=1)
   if name=='RECOVERED.sha256' and not n.endswith('.rows'):continue
   assert hashlib.file_digest(open(n,'rb'),'sha256').hexdigest()==h;rec.append(l)
  (O/name).write_text('\n'.join(rec)+'\n')
D=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('mask','<i4'),('pop','<i4'),('idx','<i4'),('y','<i4',(2,)),('pad','<i4')]);Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
def unpack(z,name):
 f=z['f'];n=len(f);i=np.flatnonzero(np.unpackbits(z[name+'_chosen'],count=n));return f[i],np.unpackbits(z[name+'_sell'],count=n)[i]
def saved(v,fn,key,mode,typ):
 if v==18:
  z0=npz(v,'decision_bundle_'+fn.split('_')[-1]);prefix='competition_decisions__1__';z={'f':z0['f'],**{k[len(prefix):]:z0[k] for k in z0.files if k.startswith(prefix)}}
 elif v==19:
  a=npz(v,fn.replace('decisions','packed'));k=f'{mode}_{key}';f=a['f'];b=np.unpackbits(a[k],axis=1,count=len(f));c=b[0]+2*b[1]+4*b[2];i=np.flatnonzero(c);stage=(c[i]-1)//2;d=np.vstack([f-1,f-1+a['delta'].astype('i4')]);return (d[stage,i]+1).astype('i4'),((c[i]-1)%2).astype('i1')
 else:z=npz(v,fn)
 if typ=='bits':f,s=unpack(z,key)
 elif typ=='fixed':
  a=z[f'{mode}_{key}'];i=np.flatnonzero(a>=0);f,s=z['f'][i],a[i]
 elif typ=='full':f,s=np.fromfile(f'/tmp/aovl17/m{fn.removeprefix("decisions").removesuffix(".npz")}.rows',D)['f'][z[f'{mode}_{key}_i']],z[f'{mode}_{key}_s']
 else:
  k=f'{mode}_{key}';i=z[k+'_i'];f=z['d'][z[k+'_k'],i]+1;s=z[k+'_s']
 return f.astype('i4'),s.astype('i1')
# Model selection frozen from previous research findings, not 15s outcomes.
def configs(m):
 out=[]
 def add(label,v,fn,key,mode,typ,score):
  f,s=saved(v,fn,key,mode,typ);a=csv(v,score);a=a[(a.schedule==mode)&(a.model==key)];
  if 'month' in a:a=a[a.month==m]
  assert len(a)==1,(label,m,len(a));out.append((label,f,s,a.iloc[0]))
 for k,mode in [('R64 balanced',0),('R61 broad',1)]:add(k,21,f'decisions{m}.npz','parent',mode,'fixed',f'monthly_{m}.csv')
 for mode,label in [(0,'balanced'),(1,'broad')]:add('R141 competition '+label,21,f'decisions{m}.npz','R141_full_compete',mode,'full',f'monthly_{m}.csv')
 add('R99 broad',16,f'policy_decisions_1_{m}.npz','R99_unified',1,'bits','policy_monthly.csv')
 add('R108 broad',17,f'regime_decisions_1_{m}.npz','R108_joint_htf',1,'bits',f'regime_monthly_{m}.csv')
 add('R131 broad',21,f'decisions{m}.npz','R131',1,'fixed',f'monthly_{m}.csv')
 for key in ('R120_volume','R120_cash'):add(key.replace('_',' ')+' broad',18,f'competition_decisions_1_{m}.npz',key,1,'bits',f'comp_monthly_{m}.csv')
 add('R125 volume broad',19,f'decisions{m}.npz','R125_volume',1,'stage',f'monthly_{m}.csv')
 return out
def stats(g,s):
 v=g[:,0]>0;b=g[:,1];a=g[:,2];n=len(g);ix=np.arange(n);anywin=v&((b>0)|(a>0));both=v&(b>0)&(a>0);exclusive=anywin&~both
 d=dict(trades=n,strict=int(v.sum()),unknown=int((~v).sum()),opportunity=int(anywin.sum()),both=int(both.sum()),buy_only=int((v&(b>0)&(a<=0)).sum()),sell_only=int((v&(a>0)&(b<=0)).sum()),neither=int((v&(a<=0)&(b<=0)).sum()),oracle_net=int(np.maximum(b[v],a[v]).sum(dtype='i8')))
 if s is None:return d
 y=g[ix,1+s];other=g[ix,2-s];w=v&(y>0);pre=g[ix,9+s];last=g[ix,5+s];pkadv=g[ix,15+s];first=g[ix,7+s];minp=g[ix,3+s];pt=g[ix,13+s]
 d.update(wins=int(w.sum()),losses=int((v&(y<0)).sum()),zero=int((v&(y==0)).sum()),net_cents=int(y[v].sum(dtype='i8')),gross_profit=int(y[w].sum(dtype='i8')),gross_loss=int(y[v&(y<0)].sum(dtype='i8')),exclusive_correct=int((exclusive&w).sum()),best_correct=int((v&(y>other)).sum()),best_tie=int((v&(y==other)).sum()),regret=int((np.maximum(y[v],other[v])-y[v]).sum(dtype='i8')),both_weaker=int((both&(y<other)).sum()),wins20=int((v&(y>20)).sum()),wins100=int((v&(y>100)).sum()),mark_positive=int((v&(last>0)).sum()),mark_net=int(last[v].sum(dtype='i8')),win_pre50=int((w&(pre<=-50)).sum()),win_pre100=int((w&(pre<=-100)).sum()),win_pre200=int((w&(pre<=-200)).sum()),win_peakadv100=int((w&(pkadv<=-100)).sum()),win_trough100=int((w&(minp<=-100)).sum()),first_ms_sum=int(first[w].sum(dtype='i8')),peak_ms_sum=int(pt[w].sum(dtype='i8')),win_1s=int((w&(first<=1000)).sum()),win_3s=int((w&(first<=3000)).sum()),win_5s=int((w&(first<=5000)).sum()),win_10s=int((w&(first<=10000)).sum()),win_15s=int((w&(first<=15000)).sum()),win_20s=int((w&(first<=20000)).sum()))
 return d

def main(m):
 r=np.fromfile(f'/tmp/aovl17/m{m}.rows',D);q=np.memmap(f'/tmp/aovl16/raw/month{m:02}.bin',Q,'r');cfg=configs(m);f=np.unique(np.concatenate([r['f']]+[x[1] for x in cfg]));f.tofile('/tmp/readiness_f.bin');subprocess.run(['/tmp/readiness_scan',f'/tmp/aovl16/raw/month{m:02}.bin','/tmp/readiness_f.bin','/tmp/readiness_g.bin'],check=True);g=np.memmap('/tmp/readiness_g.bin','i4','r',shape=(len(f),2,17));idx=np.searchsorted(f,r['f']);gg=g[idx];v=gg[:,1,0]>0;assert np.array_equal(v,r['valid']>0);assert np.array_equal(gg[v,1,1:3],r['y'][v]);assert (gg[v,0,0]>0).all();rows=[];paired=[];qa=[]
 for h,H in enumerate((15,30)):
  for pop in [-1,0,1,2,3]:
   k=np.ones(len(r),bool) if pop==-1 else r['pop']==pop;rows.append(dict(month=m,model='candidate population' if pop==-1 else f'population {pop}',side='all',horizon=H,**stats(gg[k,h],None)))
 for label,F,S,expected in cfg:
  i=np.searchsorted(f,F);G=g[i];assert len(np.unique(F))==len(F);assert np.isin(S,[0,1]).all();order=np.argsort(F);F=F[order];S=S[order];G=G[order];assert (q['t'][F]-q['t'][F-1]<=2000).all();assert (np.arange(len(F))-np.searchsorted(np.sort(q['t'][F]+30000),q['t'][F-1],'left')).max(initial=0)<3
  for h,H in enumerate((15,30)):
   for side in ('all','BUY','SELL'):
    k=np.ones(len(F),bool) if side=='all' else S==(side=='SELL');d=stats(G[k,h],S[k]);rows.append(dict(month=m,model=label,side=side,horizon=H,**d))
    if H==30 and side=='all':
     for name in ['trades','strict','wins','net_cents','unknown']:
      assert int(expected[name])==d[name],(label,m,name,expected[name],d[name])
     qa.append(dict(month=m,model=label,metrics=5,trades=len(F)))
  for side in ('all','BUY','SELL'):
   k=(G[:,1,0]>0)&(np.ones(len(F),bool) if side=='all' else S==(side=='SELL'));u=G[k];s=S[k];j=np.arange(len(s));y15=u[j,0,1+s];y30=u[j,1,1+s];p15=u[:,0,1:3].max(1);p30=u[:,1,1:3].max(1);later=(y15<=0)&(y30>0);w=y30>0;pre=u[j,1,9+s];paired.append(dict(month=m,model=label,side=side,strict=len(s),win15=int((y15>0).sum()),win30=int(w.sum()),late_win=int(later.sum()),late_win_pre100=int((later&(pre<=-100)).sum()),late_win_pre200=int((later&(pre<=-200)).sum()),opportunity15=int((p15>0).sum()),opportunity30=int((p30>0).sum()),net15=int(y15.sum(dtype='i8')),net30=int(y30.sum(dtype='i8')),peak_gain=int((y30-y15).sum(dtype='i8')),winning_peak_after15=int((w&(u[j,1,13+s]>15000)).sum()),first15_wins_still_positive_at15=int(((y15>0)&(u[j,0,5+s]>0)).sum())))
 # independent scalar checks raw quotes at both horizons
 rng=np.random.default_rng(20261128+m);checks=0
 for ix in rng.choice(len(f),300,replace=False):
  F=int(f[ix]);t=int(q['t'][F]);
  for h,H in enumerate((15000,30000)):
   j=int(np.searchsorted(q['t'],t+H,'right'));valid=j>F+1 and j<len(q) and np.diff(q['t'][F:j+1]).max(initial=0)<=2000;assert valid==bool(g[ix,h,0]);checks+=1
   if valid:
    y=np.stack([q['b'][F+1:j]-q['a'][F]-2,q['b'][F]-q['a'][F+1:j]-2],1);assert np.array_equal(y.max(0),g[ix,h,1:3]);assert np.array_equal(y[-1],g[ix,h,5:7]);checks+=4
 pd.DataFrame(rows).to_csv(O/f'month_{m}.csv',index=False);pd.DataFrame(paired).to_csv(O/f'paired_{m}.csv',index=False);pd.DataFrame(qa).to_csv(O/f'qa_{m}.csv',index=False);(O/f'done_{m}').write_text(f'complete {len(f)} unique paths; {checks} scalar checks\n');print('month',m,len(f),checks,flush=True)
if __name__=='__main__':
 if sys.argv[1]=='verify':verify()
 else:main(int(sys.argv[1]))
