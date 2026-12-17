"""4N: entry hypothesis persistence, independent profit/loss early exits."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import sys,pathlib,importlib.util,ctypes as C,numpy as np,pandas as pd,json
D=pathlib.Path(__file__).resolve().parent;B=D.parent
spec=importlib.util.spec_from_file_location('m4',B/'H06R4M/run.py');m4=importlib.util.module_from_spec(spec);spec.loader.exec_module(m4)
h=m4.h;hh=m4.hh;CF=m4.CF;LAT=m4.LAT;P=C.c_void_p;ptr=lambda a:a.ctypes.data
L=C.CDLL(str(D/'dehv.so'));L.scan.argtypes=[P,C.c_int,P,P,C.c_int,P,P,P,C.c_int];A=10;F=32;NA=-1000000000;W=pathlib.Path('/tmp/h06_work/4n');W.mkdir(exist_ok=True);MODES=['economic','dehv','teacher_dehv'];ROLES=['profit','loss'];AGES=[500,1000,2000,3000,5000,8000,12000,18000,24000,27000]
def scan(q,f,s,labels=True):
 f=np.ascontiguousarray(f,'i4');s=np.ascontiguousarray(s,'i1');x=np.zeros((len(f),A,F),'f4');o=np.full((len(f),A),-1,'i4');y=np.full((len(f),A,4),NA,'i4');L.scan(ptr(q),len(q),ptr(f),ptr(s),len(f),ptr(x),ptr(o),ptr(y),int(labels));return x,o,y

def feature(q,f,s,r,labels=True):
 x,o,y=scan(q,f,s,labels);i,j=np.where((o>0)&((r[:,None]<=0)|(o<r[:,None])));xx=x[i,j];off=o[i,j];v=np.where(s[i]==0,q['b'][f[i]+off]-q['a'][f[i]]-2,q['b'][f[i]]-q['a'][f[i]+off]-2);g=(s[i]*3+np.where(v>0,2,xx[:,31]>0)).astype('i1');return dict(f=f,s=s,r=r,t=q['t'][f],x=xx,o=off,i=i.astype('i4'),g=g,y=y[i,j],v=v,age=j.astype('i1')),(x,o,y)
def data(q,gap,f,s,r):
 z,full=feature(q,f,s,r);i=z['i'];ds=[];ks=[];damage=[]
 for l in LAT:
  v,k,_=h.grade(q,gap,f[i],s[i],z['o'],l);b,bk,_=h.grade(q,gap,f,s,r,l);ds.append(v-b[i]);ks.append(k&bk[i]);damage.append((b[i]>0)&(v<=0))
 z['joint']=np.logical_and.reduce(ks);z['delta']=np.min(ds,axis=0).astype('f4');z['damage']=np.logical_or.reduce(damage);return z,full

def target(z):
 y=z['y'];v=z['v'];return np.column_stack([y[:,0]>0,(y[:,0]<=0)&(y[:,1]>0),y[:,0]>=v+25,y[:,2]<=v-50]).astype('f4')
def base(x,mode):
 if mode=='economic':return x[:,:9]
 return np.column_stack([x,x[:,9:30]**2,x[:,[10,11,12,13,14,17,20,26,28]]*x[:,1:2],x[:,[13,14,17,19,20,27,29]]*x[:,5:6]]).astype('f4')
def teacher(z,cut):
 models={};yy=target(z)
 for g in range(6):
  ix=np.flatnonzero((z['t'][z['i']]+32000<cut)&(z['g']==g)&(z['y'][:,0]!=NA));
  if len(ix)>40000:ix=np.random.default_rng(4200+g).choice(ix,40000,False)
  if len(ix)>=100:models[g]=hh.ridge(base(z['x'][ix],'dehv'),yy[ix])
 return models
def design(z,ix,mode,tc):
 b=base(z['x'][ix],mode)
 if mode=='teacher_dehv':
  pp=np.zeros((len(ix),4),'f4');g=z['g'][ix]
  for k,w in tc.items():
   a=g==k;pp[a]=np.clip(hh.pred(b[a],w),0,1)
  b=np.column_stack([b,pp])
 return b
def train(z,mask,mode,tc):
 co={}
 for g in range(6):
  ix=np.flatnonzero(mask[z['i']]&z['joint']&(z['g']==g));
  if len(ix)<100:continue
  if len(ix)>40000:ix=np.random.default_rng(4290+g).choice(ix,40000,False)
  d=z['delta'][ix].clip(-1500,1500);pen=20 if g%3==2 else 100;y=np.column_stack([d-pen*z['damage'][ix],z['damage'][ix]]).astype('f4');co[g]=hh.ridge(design(z,ix,mode,tc),y)
 return co
def predict(z,mode,co,tc):
 out=np.full(len(z['i']),-1e9,'f4')
 for g,w in co.items():
  ix=np.flatnonzero(z['g']==g);out[ix]=hh.pred(design(z,ix,mode,tc),w)[:,0]
 return out
def decide(z,p,th,role):
 if th is None:return z['r'].copy()
 use=(p>th)&((z['g']%3==2) if role=='profit' else (z['g']%3!=2));rr=np.full(len(z['f']),2**30,'i4');np.minimum.at(rr,z['i'][use],z['o'][use]);return np.where(rr<2**30,rr,z['r'])
def score(q,gap,z,r,mask,l):return hh.f4.score(q,gap,z['f'],z['s'],z['r'],r,mask,l)
def atlas(z,m,c):
 x=z['x'];y=z['y'];v=z['v'];valid=y[:,0]!=NA;yy=target(z);p=(x[:,13]>=.5).astype('i1');vel=np.where(z['g']%3==2,x[:,29]>=.10,x[:,28]>=.10).astype('i1');g=((z['age'].astype('i4')*6+z['g'])*2+p)*2+vel;sz=A*24
 counts=np.bincount(g,minlength=sz);out=[np.bincount(g[valid],minlength=sz)]+[np.bincount(g[valid],weights=yy[valid,j],minlength=sz) for j in range(4)]+[np.bincount(g[valid],weights=y[valid,0]-v[valid],minlength=sz)]
 return [dict(month=m,config=c,age_ms=AGES[k//24],group=(k//4)%6,pressure=(k//2)%2,velocity=k%2,n=int(counts[k]),**dict(zip(['complete','recover','opposite_only','gain25','adverse50','best_delta'],[int(a[k]) for a in out]))) for k in np.flatnonzero(counts)]
def main(m):
 q=h.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');sf,ss,se=hh.f4.ledger(m,q);valid=(se>sf+1)&(q['t'][se]-q['t'][sf]<=30000)&(gap[se]==gap[sf]);sx=np.flatnonzero(valid);sx=np.sort(np.random.default_rng(844220+m).choice(sx,min(5000,len(sx)),False));src,_=feature(q,sf[sx],ss[sx],se[sx]-sf[sx]-1);np.savez(W/f'source_{m}.npz',**src);rows=[];at=atlas(src,m,'source sample');cal=[];qa=[];models={};gates={};tc={};saved={}
 if m>1:
  with np.load(W/f'data_{m-1}.npz') as p:prev={n:p[n] for n in p.files}
  with np.load(W/f'source_{m-1}.npz') as p:ps={n:p[n] for n in p.files}
  days=np.unique(prev['t']//86400000);early=days[int(.35*len(days))]*86400000;cut=days[int(.65*len(days))]*86400000;fm=(prev['t']>=early)&(prev['t']+32000<cut);cm=prev['t']>=cut;tc=teacher(ps,early);pq=h.raw(m-1);pg=np.r_[0,np.cumsum(np.diff(pq['t'])>2000,dtype='i4')].astype('i4')
  for mode in MODES:
   co=train(prev,fm,mode,tc);models[mode]=co;pp=predict(prev,mode,co,tc)
   for role in ROLES:
    key=mode+'_'+role;best=0;gates[key]=None
    for th in (0,10,25,50):
     rr=decide(prev,pp,th,role);sc=[score(pq,pg,prev,rr,cm,l) for l in LAT];v=min(x['delta_cents'] for x in sc);lost=max(x['lost_known'] for x in sc);cal.append(dict(month=m,policy=key,threshold=th,worst_delta=v,lost_known=lost,changed=sc[0]['changed']))
     if v>best and lost==0 and sc[0]['changed']>=30:best=v;gates[key]=th
  del prev,ps,pq,pg
 for c in CF:
  d=h.load_entries(m,c);f=d['fill_ordinal'];s=d['side'];assert np.array_equal(q['t'][f],d['fill_ms']) and np.array_equal(q['b'][f],d['fill_bid_cents']) and np.array_equal(q['a'][f],d['fill_ask_cents']);r=np.load(B/'H06R4C'/f'decisions_{m}.npz')[c].astype('i4');old=[]
  for pp in ['H06R4G','H06R4L']:
   with np.load(B/pp/f'decisions_{m}.npz') as p:old.extend(p[c+'_indices'])
  pool=np.setdiff1d(np.arange(len(f)),np.array(old));n=6000 if c==CF[0] else 2000;ix=np.sort(np.random.default_rng(844200+m+100*CF.index(c)).choice(pool,n,False));z,full=data(q,gap,f[ix],s[ix],r[ix]);x,o,y=full;ids=np.arange(0,len(ix),max(1,len(ix)//32));cut=int(z['f'][ids[len(ids)//2]])+25;ids=ids[z['f'][ids]<cut];xp,op,_=scan(q[:cut],z['f'][ids],z['s'][ids],False);ok=op>0;np.testing.assert_array_equal(op[ok],o[ids][ok]);np.testing.assert_array_equal(xp[ok],x[ids][ok]);qa.append(dict(month=m,config=c,paths=len(ix),events=len(z['i']),joint=int(z['joint'].sum()),prefix_checks=int(ok.sum())*F,source_rows=len(sf),source_sample=len(sx)));at+=atlas(z,m,c);req={'reference':z['r']}
  for mode,co in models.items():
   p=predict(z,mode,co,tc)
   for role in ROLES:
    key=mode+'_'+role;req[key]=decide(z,p,gates[key],role);req[key+'_shadow']=decide(z,p,0,role)
   a=req[mode+'_profit'];b=req[mode+'_loss'];r0=z['r'];req[mode+'_combined']=np.where(a==r0,b,np.where(b==r0,a,np.minimum(a,b)))
  for key,rr in req.items():
   for l in LAT:rows.append(dict(month=m,config=c,policy=key,lat=l,**score(q,gap,z,rr,np.ones(len(ix),bool),l)))
   saved[c+'_'+key]=rr
  saved[c+'_indices']=ix
  if c==CF[0]:np.savez(W/f'data_{m}.npz',**z)
  print(m,c,len(ix),len(z['i']),flush=True)
 for name,val in [('score',rows),('cal',cal),('atlas',at),('qa',qa)]:pd.DataFrame(val).to_csv(D/f'{name}_{m}.csv',index=False)
 np.savez_compressed(D/f'models_{m}.npz',**{f'teacher_{g}':w for g,w in tc.items()},**{f'{mode}_{g}':w for mode,co in models.items() for g,w in co.items()});np.savez_compressed(D/f'decisions_{m}.npz',**saved);(D/f'gates_{m}.json').write_text(json.dumps(gates));names=[f'{n}_{m}.csv' for n in ['score','cal','atlas','qa']]+[f'{n}_{m}.npz' for n in ['models','decisions']]+[f'gates_{m}.json'];(D/f'complete_{m}.json').write_text(json.dumps({n:h.sha(D/n) for n in names}));print('SEALED',m,gates,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
