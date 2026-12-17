# Second pass: stage-paired evidence update on archived parent union; no new candidate locations.
from research import *
import research as core
Bdir=T/'paired';Bdir.mkdir(exist_ok=True)
rng=np.random.default_rng(19126);AR=rng.normal(0,.10,(216,24)).astype('f4');PH=rng.uniform(-np.pi,np.pi,24).astype('f4')
def acquire(m):
 r=np.fromfile(P/f'm{m}.rows',D);old=np.load(V/f'input{m}.npz');i=np.searchsorted(r['f'],old['f']);assert np.array_equal(r['f'][i],old['f']);take=(old['p']>=0).any(1);i=i[take];p=old['p'][take].copy();r=r[i].copy();q=np.memmap(V/f'raw/month{m:02}.bin',Q,'r');prefix=Bdir/f'm{m}';
 if not (Bdir/f'done_scan{m}').exists():
  # reuse full-pop stage cache when present, otherwise scanner rerun only on parent rows
  if all((T/f'm{m}.{k}').exists() for k in range(3)):
   try:
    for k in range(3):np.memmap(T/f'm{m}.{k}',S,'r')[i].tofile(str(prefix)+f'.{k}')
   except FileNotFoundError:
    r.tofile(str(prefix)+'.rows');subprocess.run([str(T/'stages'),str(prefix)+'.rows',str(V/f'raw/month{m:02}.bin'),str(prefix)],check=True)
  else:r.tofile(str(prefix)+'.rows');subprocess.run([str(T/'stages'),str(prefix)+'.rows',str(V/f'raw/month{m:02}.bin'),str(prefix)],check=True)
  (Bdir/f'done_scan{m}').write_text(str(len(r)))
 z=[np.memmap(str(prefix)+f'.{k}',S,'r') for k in range(3)];n=len(r);d=np.ascontiguousarray(np.stack([s['d'] for s in z]));el=np.ascontiguousarray(np.stack([s['eligible'] for s in z]),dtype='u1');assert len(z[0])==n;return r,p,z,q,d,el

def fx(a,k,i):
 r,p,z,*_=a;x=np.asarray(z[0]['x'][i]);v=np.asarray(z[k]['x'][i]);return np.column_stack([x,v,v-x]).astype('f4')
def bfun(x,mu,sd):
 u=np.clip((x-mu)/sd,-6,6);v=np.tanh(u);cols=np.array([0,1,2,3,6,8,9,10,14,16,17,18,22,24,25,26,30,32,33,34,38,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,58,59,60,61,62,63,64,65,66,67,68,69,70,71]);inter=v[:,cols]*v[:,cols+144];return np.ascontiguousarray(np.column_stack([np.ones(len(x),'f4'),v,np.cos(u@AR+PH),inter]),'f4')
def model(a,m,k):
 hist=[np.load(Bdir/f'train{h}_{k}.npz') for h in range(max(1,m-2),m)];X=np.concatenate([h['x'] for h in hist]);Y=np.concatenate([h['y'] for h in hist]);Pp=np.concatenate([h['p'] for h in hist]);mu=X.mean(0);sd=np.maximum(X.std(0),.03);B=bfun(X,mu,sd);out=np.zeros((len(a[0]),2,2),'f4');heads={}
 for s in (0,1):
  y=Y[:,s];o=Y[:,1-s];w=(y>0).astype('f4')-(o>0);cash=np.clip((y-o)/100,-10,10);tar=np.column_stack([w,cash,(y>0),np.clip(y/100,-3,10)]).astype('f4');idx=(Pp==1-s).any(1);W=fit(B[idx],tar[idx],750);U=fit(B,tar,750);heads[f'cor{s}']=W;heads[f'all{s}']=U
  for lo in range(0,len(out),25000):
   i=slice(lo,min(len(out),lo+25000));bb=bfun(fx(a,k,i),mu,sd);g=bb@W;h=bb@U;out[i,0,s]=g[:,0]+.18*g[:,1];out[i,1,s]=h[:,2]+.12*h[:,3]
 np.savez_compressed(O/f'paired_heads{m}_{k}.npz',mu=mu,sd=sd,AR=AR,PH=PH,**heads);return out

def cal_corr(a,mode,k,score):
 r,p,z,*_=a;p=p[:,mode];y=np.column_stack([z[k]['b'],z[k]['s']]);v=(z[k]['valid']>0)&(z[k]['eligible']>0);out=[]
 for s in (0,1):
  j=np.flatnonzero((p==1-s)&v);d=score[j,0,s];w=(y[j,s]>0).astype('i4')-(y[j,1-s]>0);cash=y[j,s].astype('i8')-y[j,1-s];best=(0,0);th=np.inf
  for t in np.quantile(d,[0,.25,.5,.75,.9,.95,.98,.995,.999]):
   mask=d>max(t,0);key=(int(w[mask].sum()),int(cash[mask].sum()));
   if mask.sum()>=20 and key[0]>=0 and key[1]>=0 and key>best:best=key;th=max(t,0.)
  out.append(th)
 return out

def gate(a,m,mode,k):
 if m<3:return np.full(len(a[0]),-np.inf,'f4')
 h=np.load(Bdir/f'gate{m-1}_{mode}_{k}.npz');x=h['x'];y=h['y'];mu=x.mean(0);sd=np.maximum(x.std(0),.03);B=basis(x,mu,sd);W=fit(B,y,600);np.savez_compressed(O/f'paired_gate{m}_{mode}_{k}.npz',mu=mu,sd=sd,W=W);return (basis(raw(a[0],a[2][0],slice(None)),mu,sd)@W)@np.array([1,.2],'f4')
def main(m):
 start=time.time();a=acquire(m);r,p,z,q,d,el=a;n=len(r);sc={k:model(a,m,k) for k in (1,2)} if m>=2 else {};outrows=[];cal=[];save={'f':r['f'],'d':d};pri=np.ones((3,n),'f4');
 if m>=3:prev=acquire(m-1);old=np.load(Bdir/f'pred{m-1}.npz');ps={k:old[f's{k}'] for k in (1,2)}
 gs={};sels={}
 for mode in (0,1):
  parent=p[:,mode];i=parent>=0;f=offers1(parent,parent,0);out={'parent':route(a,f,pri)};assert np.array_equal(out['parent'][0],parent)
  for k in (1,2):
   c=parent.copy();th=cal_corr(prev,mode,k,ps[k]) if m>=3 else [np.inf]*2
   if m>=2:
    for s in (0,1):c[(parent==1-s)&(sc[k][:,0,s]>th[s])]=s
   out[f'R126_update{k}']=route(a,offers1(parent,c,k),pri);out[f'R126_same{k}']=route(a,offers1(parent,parent,k),pri);cal.append(dict(month=m,schedule=mode,model=f'R126_update{k}',buy=th[0],sell=th[1]));
   sel=parent.copy()
   if m>=2:sel[i]=np.argmax(sc[k][i,1,:],1)
   sels[k]=sel;gs[k]=gate(a,m,mode,k);save[f'g{mode}_{k}']=gs[k];save[f'sel{mode}_{k}']=sel
   if m>=2:
    j=np.flatnonzero(i&(z[0]['valid']>0)&(z[k]['valid']>0)&(z[k]['eligible']>0)&(r['dt']<r['dt'][-1]-36000));y0=np.where(parent[j]==0,z[0]['b'][j],z[0]['s'][j]);yk=np.where(sel[j]==0,z[k]['b'][j],z[k]['s'][j]);yy=np.column_stack([(yk>0).astype('f4')-(y0>0),np.clip((yk-y0)/100,-8,8)]).astype('f4');np.savez(Bdir/f'gate{m}_{mode}_{k}.npz',x=raw(r,z[0],j),y=yy)
  # R127/128: causal initial choice among immediate, fast confirmation and slow confirmation; gates only use initial quote. 
  def make(pa,g1,g2,s1,s2,th):
   f=offers1(pa,pa,0);choose=np.where(g1>=g2,1,2);wait=(pa>=0)&(np.maximum(g1,g2)>th);f[0,wait]=-1;f[1,wait&(choose==1)]=s1[wait&(choose==1)];f[2,wait&(choose==2)]=s2[wait&(choose==2)];return f
  for name,obj in [('R127_quality','quality'),('R128_cash','cash'),('R128_accuracy','acc')]:
   bt=np.inf;best=None
   if m>=4:
    pp=prev[1][:,mode];ii=pp>=0;pi=np.ones((3,len(pp)),'f4');pg1=old[f'g{mode}_1'];pg2=old[f'g{mode}_2'];p1=old[f'sel{mode}_1'];p2=old[f'sel{mode}_2'];base=metrics(prev,*route(prev,offers1(pp,pp,0),pi),pp,'base',m-1,mode)
    for t in np.r_[np.quantile(np.maximum(pg1[ii],pg2[ii]),[.0,.25,.5,.75,.9,.95,.98,.99,.995,.999]),np.inf]:
     rec=metrics(prev,*route(prev,make(pp,pg1,pg2,p1,p2,t),pi),pp,'cal',m-1,mode)
     if obj=='quality' and (rec['trades']<base['trades'] or rec['wins']*base['trades']<base['wins']*rec['trades'] or rec['net_cents']<base['net_cents']):continue
     if rec['trades']<base['trades']*.995:continue
     key=(rec['wins']/rec['trades'],rec['net_cents']) if obj=='acc' else (rec['net_cents'],rec['wins'])
     if best is None or key>best:best=key;bt=float(t)
   out[name]=route(a,make(parent,gs[1],gs[2],sels[1],sels[2],bt),pri);cal.append(dict(month=m,schedule=mode,model=name,buy=bt,sell=bt))
  for name,(o,st) in out.items():
   outrows.append(metrics(a,o,st,parent,name,m,mode));j=np.flatnonzero(o>=0);save[f'{mode}_{name}_i']=j.astype('i4');save[f'{mode}_{name}_s']=o[j];save[f'{mode}_{name}_k']=st[j]
 for k in (1,2):
  j=np.flatnonzero((z[k]['valid']>0)&(z[k]['eligible']>0)&(r['dt']<r['dt'][-1]-35000));rg=np.random.default_rng(191000+m*10+k);j=rg.choice(j,min(len(j),60000),False);np.savez(Bdir/f'train{m}_{k}.npz',x=fx(a,k,j),y=np.column_stack([z[k]['b'][j],z[k]['s'][j]]),p=p[j]);
  if m>=2:save[f's{k}']=sc[k]
 # separate score cache and archive compact decisions
 np.savez(Bdir/f'pred{m}.npz',**{k:v for k,v in save.items() if k.startswith(('g','sel')) or k in ('s1','s2')});np.savez_compressed(O/f'paired_decisions{m}.npz',**{k:v for k,v in save.items() if k=='f' or k=='d' or k.endswith(('_i','_s','_k'))});pd.DataFrame(outrows).to_csv(O/f'paired_monthly_{m}.csv',index=False);pd.DataFrame(cal).to_csv(O/f'paired_calibration_{m}.csv',index=False);(O/f'paired_done{m}').write_text(str(n));print('PAIRED',m,n,round(time.time()-start,1),flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
