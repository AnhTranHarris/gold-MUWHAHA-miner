import os,sys,pathlib,ctypes as C,json,hashlib
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent/'HFT04/window'));import run04 as U
import deadline as T
H,V,R=U.H,U.V,U.R;ptr=U.ptr;P=U.P;I=U.I
E=C.CDLL(str(D/'engine.so'));E.label.argtypes=[P,I,P,P,I]+[P]*11;E.replay.argtypes=[P,I]+[P]*17+[I]+[P]*4
A=8;LAT=[0,250,1000];CUT=26500

def prepare(q,f,s,r,ix):
 z=H.extract(q,f[ix],s[ix],False);off=[0];ids=[]
 for i in range(len(ix)):
  l,h=z['off'][i:i+2];o=z['o'][l:h];age=q['t'][z['f'][i]+o]-q['t'][z['f'][i]];ref=r[ix[i]];u=np.flatnonzero((age<CUT)&((o<=ref) if ref>0 else True));age=age[u];o=o[u];b=np.where(age<=4000,age//250,16+(age-4000)//500);keep=np.r_[True,b[1:]!=b[:-1]] if len(b) else np.empty(0,bool);keep|=o==ref;ids.extend((l+u[keep]).tolist());off.append(len(ids))
 ids=np.array(ids,'i8');x=z['x'][ids];i=z['i'][ids];f=z['f'];s=z['s'];o=z['o'][ids];ord=np.ascontiguousarray(f[i]+o,'i4');gr=np.ascontiguousarray(2*s[i]+(x[:,0]>0),'i4');trend=np.ascontiguousarray(np.sign(x[:,24])*3+np.sign(x[:,36]),'i4');bn=np.ascontiguousarray(np.clip(np.floor(x[:,0]*2),-6,6),'i4');off=np.array(off,'i4');rr=np.ascontiguousarray(r[ix],'i4');n=len(f);m=len(x);req=np.zeros((m,A),'i4');fo=np.full((m,A,3),-1,'i4');val=np.zeros_like(fo);k=np.zeros(fo.shape,'u1');bf=np.full((n,3),-1,'i4');bv=np.zeros_like(bf);bk=np.zeros(bf.shape,'u1');wit=np.full(n,-1,'i4');E.label(ptr(q),len(q),ptr(f),ptr(s),n,*map(ptr,(off,ord,rr,req,fo,val,k,bf,bv,bk,wit)))
 return dict(f=f,s=s,r=rr,ix=ix,x=x,i=i,off=off,ord=ord,gr=gr,trend=trend,bn=bn,req=req,fo=fo,val=val,k=k,bf=bf,bv=bv,bk=bk,wit=wit)
def design(q,z,tc):
 x=z['x'];p=U.teachpred(x,z['gr'],tc);age=(q['t'][z['ord']]-q['t'][z['f'][z['i']]])/30000.;return np.column_stack([U.basis(x),p,age,age**2]).astype('f4'),p
def fit(q,z,tc):
 X,p=design(q,z,tc);i=z['i'];d=(z['val']-z['bv'][i,None,:]).min(2)/100;known=z['k'].all(2)&z['bk'][i].all(1)[:,None];big=z['bv'][i].min(1)>=200;gain=(z['val'].min(2)>=200).astype('f4')-big[:,None];out=[]
 for g in range(4):
  u=np.flatnonzero(z['gr']==g);xx=X[u];co=np.zeros((X.shape[1],A,5),'f4')
  for a in range(A):
   k=known[u,a];v=d[u,a];Y=np.column_stack([np.clip(v,-15,15),v>=.1,np.maximum(0,-v)*big[u],gain[u,a]]).astype('f4');co[:,a,:][:,[0,1,3,4]]=V.ridge(xx[k],Y[k]);co[:,a,2]=V.ridge(xx,k[:,None].astype('f4'))[:,0]
  out.append(co)
 return np.array(out)
def predict(q,z,tc,co):
 X,t=design(q,z,tc);p=np.zeros((len(X),A,6),'f4')
 for g in range(4):
  u=np.flatnonzero(z['gr']==g);p[u,:,:5]=(X[u]@co[g].reshape(X.shape[1],-1)).reshape(-1,A,5)
 p[:,:,1:3]=np.clip(p[:,:,1:3],0,1);p[:,:,5]=t[:,11,None];p[:,5,5]=t[:,12];p[:,6,5]=t[:,13];p[:,7,5]=t[:,:6].sum(1);return np.ascontiguousarray(p)
def table(z,p):
 sc=p[:,:,0]-.6*np.maximum(0,p[:,:,3])+.15*p[:,:,4]+.12*(p[:,:,5]-.5);sc=np.where(p[:,:,2]>=.97,sc,-1e9);a=sc.argmax(1);h=np.arange(len(a));valid=(sc[h,a]>-1e8)&z['k'][h,a].all(1)&z['bk'][z['i']].all(1);raw=p[h,a,1];truth=(z['val'][h,a]-z['bv'][z['i']]).min(1)>=10;out=np.zeros((4,5),'f4');rows=[]
 for g in range(4):
  for b in range(5):
   u=valid&(z['gr']==g)&(np.minimum(4,(raw*5).astype(int))==b);n=u.sum();s=truth[u].sum();out[g,b]=(s+10*(b+.5)/5)/(n+10);rows.append(dict(group=g,bin=b,n=int(n),success=int(s),p=float(out[g,b])))
 return out,rows
def replay(q,z,p,gate,cal,mode):
 n=len(z['f']);row=np.full(n,-1,'i4');a=row.copy();cf=np.zeros(n,'f4');dg=np.zeros(4,'i8');gate=np.ascontiguousarray(gate,'f4');cal=np.ascontiguousarray(cal,'f4');E.replay(ptr(q),n,*map(ptr,(z['f'],z['off'],z['ord'],z['gr'],z['trend'],z['bn'],p,z['req'],z['fo'],z['val'],z['k'],z['bf'],z['bv'],z['bk'],z['wit'],gate,cal)),mode,*map(ptr,(row,a,cf,dg)));return row,a,cf,dg
def scores(q,z,row,a,cf):
 sel=row>=0;v=z['bv'].copy();k=z['bk'].copy();fo=z['bf'].copy();v[sel]=z['val'][row[sel],a[sel]];k[sel]=z['k'][row[sel],a[sel]];fo[sel]=z['fo'][row[sel],a[sel]];out=[];known=k.all(1)&z['bk'].all(1)&sel;truth=(v-z['bv']).min(1)>=10
 for l in range(3):
  ok=k[:,l].astype(bool);bk=z['bk'][:,l].astype(bool);common=ok&bk;b=z['bv'][:,l];a0=v[:,l];age=q['t'][np.maximum(0,fo[:,l])]-q['t'][z['f']];out.append(dict(lat=LAT[l],n=len(v),known=int(ok.sum()),baseknown=int(bk.sum()),cash=int(a0[ok].sum()),base=int(b[bk].sum()),delta=int((a0-b)[common].sum()),lost=int((bk&~ok).sum()),new=int((ok&~bk).sum()),large=int((ok&(a0>=200)).sum()),large_lost=int((common&(b>=200)&(a0<200)).sum()),large_gain=int((common&(b<200)&(a0>=200)).sum()),grosswin=int(a0[ok&(a0>0)].sum()),grossloss=int(a0[ok&(a0<=0)].sum()),selected=int(sel.sum()),late=int((ok&(age>=30000)).sum()),maxfill=int(age[ok].max()) if ok.any() else 0,conf_n=int(known.sum()),conf_sum=float(cf[known].sum()),success=int(truth[known].sum()),brier=float(((cf[known]-truth[known])**2).sum())))
 return out
def loadtc(m):
 mod=np.load(U.D/f'model_{m}.npz');return {g:mod[f't{g}'] for g in range(4)}
def pick(q,f,pool,n,seed):
 b=q['t'][f]//1800000;bs=np.unique(b[pool]);rng=np.random.default_rng(seed);chosen=[];count=0;cnt=dict(zip(*np.unique(b[pool],return_counts=True)))
 for v in rng.permutation(bs):
  chosen.append(v);count+=cnt[v]
  if count>=n:break
 return pool[np.isin(b[pool],chosen)]
def fitmonth(m):
 q=R.raw(m-1);g=V.gap(q);f,s,r=V.read(m-1,R.CF[0],q,g);days=np.unique(q['t'][f]//86400000);a,b,c=[days[int(len(days)*x)]*86400000 for x in [.30,.65,.82]];tc=loadtc(m);t=q['t'][f];pool=np.flatnonzero((t>=a)&(t<b-32000));ix=np.sort(np.random.default_rng(m+500).choice(pool,min(1600,len(pool)),replace=False));z=prepare(q,f,s,r,ix);co=fit(q,z,tc);del z
 ix=pick(q,f,np.flatnonzero((t>=b)&(t<c-32000)),650,m+501);z=prepare(q,f,s,r,ix);p=predict(q,z,tc,co);cal,rows=table(z,p);pd.DataFrame(rows).to_csv(D/f'confidence_cal_{m}.csv',index=False);del z,p
 ix=pick(q,f,np.flatnonzero(t>=c),900,m+502);z=prepare(q,f,s,r,ix);p=predict(q,z,tc,co);gates={};rows=[]
 for mode in range(4):
  gate=np.array([1e6]*4+[1.]*4,'f4')
  for role in [0,1]:
   best=0
   for th,prob in [(0,.25),(.10,.30),(.25,.35),(.50,.40)]:
    gg=np.array([th if j%2==role else 1e6 for j in range(4)]+[prob]*4,'f4');row,act,cf,dg=replay(q,z,p,gg,cal,mode);ss=scores(q,z,row,act,cf);worst=min(x['delta'] for x in ss);rows.append(dict(mode=mode,role=role,th=th,prob=prob,worst=worst,selected=ss[0]['selected'],lost=max(x['lost'] for x in ss),large=ss[0]['large_lost']-ss[0]['large_gain']))
    if worst>best and ss[0]['selected']>=5 and max(x['lost'] for x in ss)==0 and ss[0]['large_lost']<=ss[0]['large_gain']+2:best=worst;gate[role]=gate[role+2]=th;gate[4+role]=gate[6+role]=prob
  gates[str(mode)]=gate.tolist()
 np.savez_compressed(D/f'model_{m}.npz',co=co,cal=cal);(D/f'gate_{m}.json').write_text(json.dumps(gates));pd.DataFrame(rows).to_csv(D/f'gate_cal_{m}.csv',index=False);print('FIT',m,gates,flush=True)
def evaluate(m,stage,ci=0):
 q=R.raw(m);g=V.gap(q);f,s,r=V.read(m,R.CF[ci],q,g);b=q['t'][f]//1800000;used=np.concatenate([U.blocks(q,f,m,ci,st)[1] for st in range(3)]);pool=np.flatnonzero(~np.isin(b,used));ix0=pick(q,f,pool,400,5500+m+ci*100);pool=pool[~np.isin(b[pool],np.unique(b[ix0]))];ix=ix0 if stage==0 else pick(q,f,pool,1400,5600+m+ci*100)
 z=prepare(q,f,s,r,ix);mod=np.load(D/f'model_{m}.npz');p=predict(q,z,loadtc(m),mod['co']);cal=mod['cal'];gates=json.loads((D/f'gate_{m}.json').read_text());rows=[];out={'ix':ix,'blocks':np.unique(b[ix]),'basefill':z['bf']};checks=0
 for l,lat in enumerate(LAT):
  v,k,late,age,*_=T.timer(q,g,z['f'],z['s'],z['r'],CUT,lat);np.testing.assert_array_equal(k,z['bk'][:,l].astype(bool));np.testing.assert_array_equal(v[k],z['bv'][k,l]);checks+=len(ix)
 for mode,name in enumerate(['direct','selected_cal','actual','dual']):
  row,act,cf,dg=replay(q,z,p,gates[str(mode)],cal,mode);ss=scores(q,z,row,act,cf);sel=row>=0;rr=np.full(len(ix),-999999,'i4');rr[sel]=z['req'][row[sel],act[sel]];out[name+'_req']=rr;out[name+'_action']=act;out[name+'_confidence']=cf;out[name+'_anchor']=np.where(sel,z['ord'][np.maximum(row,0)],-1);rows.extend(dict(policy=name,actual=int(dg[0]),corrective=int(dg[1]),actual_hits=int(dg[2]),corrective_hits=int(dg[3]),**x) for x in ss)
 rng=np.random.default_rng(m+stage);pc=0;fc=0
 for h in rng.choice(len(z['ord']),min(12,len(z['ord'])),replace=False):
  i=z['i'][h];j=z['ord'][h];zz=H.extract(q[:j+1],z['f'][i:i+1],z['s'][i:i+1],False);np.testing.assert_array_equal(zz['x'][-1],z['x'][h]);pc+=96
  for a in range(A):
   req=int(z['req'][h,a]);t=int(q['t'][req] if req>=0 else q['t'][z['f'][i]]-req-1);start=req+1 if req>=0 else np.searchsorted(q['t'],t,side='right')
   for l,lat in enumerate(LAT):
    u=max(start,np.searchsorted(q['t'],t+lat));ok=u<len(q) and g[u]==g[z['f'][i]] and q['t'][u]-q['t'][z['f'][i]]<30000;assert ok==bool(z['k'][h,a,l]);assert not ok or u==z['fo'][h,a,l];fc+=1
 tag=f'{m}_{ci}_{stage}';np.savez_compressed(D/f'req_{tag}.npz',**out);pd.DataFrame(rows).assign(month=m,ci=ci,stage=stage,events=len(z['ord'])).to_csv(D/f'score_{tag}.csv',index=False);(D/f'qa_{tag}.json').write_text(json.dumps(dict(n=len(ix),prefix=pc,fill=fc,timer=checks,sha=hashlib.sha256((D/f'req_{tag}.npz').read_bytes()).hexdigest())));print('EVAL',tag,len(ix),len(z['ord']),flush=True)
if __name__=='__main__':
 m=int(sys.argv[1]);fitmonth(m) if sys.argv[2]=='fit' else evaluate(m,int(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else 0)
