import os
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',DDEI_RAW=os.environ.get('DDEI_RAW','/tmp/ddei07raw'))
import sys,pathlib,ctypes as C,json
import numpy as np,pandas as pd
D=pathlib.Path(__file__).resolve().parent;import importlib.util;sp=importlib.util.spec_from_file_location('ddei11_run',D.parent/'DDEI11'/'run.py');A=importlib.util.module_from_spec(sp);sp.loader.exec_module(A)
R=A.R;P=C.c_void_p;ptr=lambda a:a.ctypes.data;L=C.CDLL(str(D/'atlas.so'));L.atlas.argtypes=[P,C.c_int,P,P,P,P,C.c_int,P,P]
AGE=[5,10,20];BAR=[50,100,200];H=[2,5,30];SH=(3,2,3,2,6,2,3,3,19);NAMES=['n','exec_fav','exec_adv','exec_none','obs_fav','obs_adv','obs_none','obs_fav_res','obs_adv_res','obs_fav_ret','obs_adv_ret','both','reserve','adverse','ever_gain','ever_loss','fav_switch','adv_switch','obs_unresolved'];EN=['paths','strict','superior','inferior','selected_peak','opposite_peak','selected_positive','reference_known','reference_cash']
def prov(m,c,f,s):
 t=A.trace(m,c,f,s);p=np.zeros(len(f),'i1');p[t[:,1]>0]=1;k=(t[:,0]>0)&(t[:,1]==0);p[k]=2+np.argmax(t[k,13:17],axis=1);return p

def calc(q,f,s,r,p):
 f,s,r,p=[np.ascontiguousarray(a,d) for a,d in [(f,'i4'),(s,'i1'),(r,'i4'),(p,'i1')]];o=np.zeros(SH,'i8');e=np.zeros((6,2,9),'i8');L.atlas(ptr(q),len(q),ptr(f),ptr(s),ptr(r),ptr(p),len(f),ptr(o),ptr(e));return o,e

def check(q,gap,f,s,r,p):
 o=np.zeros(SH,'i8');e=np.zeros((6,2,9),'i8')
 for a,side,ref,pr in zip(f,s,r,p):
  t0=q['t'][a];end=np.searchsorted(q['t'],t0+30000,side='right');en=e[pr,side];en[0]+=1
  if end>=len(q) or end<a+3 or gap[end]!=gap[a]:continue
  en[1]+=1;ca=lambda j,ss: (q['b'][j]-q['a'][a]-2 if ss==0 else q['b'][a]-q['a'][j]-2);b=ca(np.arange(a+2,end),side).max();opp=ca(np.arange(a+2,end),1-side).max();rel=np.sign(b-opp)+1;en[2:7]+=[rel==2,rel==0,b,opp,b>0];
  if ref>0 and a+ref+1<end:en[7:]+=[1,ca(a+ref+1,side)]
  for k,age in enumerate(AGE):
   at=np.searchsorted(q['t'],t0+1000*age)
   if at>=end or q['t'][at]>t0+1000*age+500 or (ref>0 and at>=a+ref):continue
   mark=ca(at,side);pos=int(mark>0)
   for l,lat in enumerate([0,1000]):
    for h,hor in enumerate(H):
     lim=min(t0+30000,q['t'][at]+1000*hor);last=np.searchsorted(q['t'],lim,side='right');req=np.arange(at,last);ex=np.maximum(req+1,np.searchsorted(q['t'],q['t'][req]+lat));known=ex<last
     if not known[0]:continue
     now=ca(ex[0],side);dv=np.zeros(len(req),'i4');dv[known]=ca(ex[known],side)-now;md=ca(req,side)-mark;firsts=[]
     for bi,bar in enumerate(BAR):
      ef=np.flatnonzero(known&(np.abs(dv)>=bar));of=np.flatnonzero((np.abs(md)>=bar)&(np.arange(len(req))>0));first=int(np.sign(dv[ef[0]])) if len(ef) else 0;obs=int(np.sign(md[of[0]])) if len(of) else 0;res=bool(known[of[0]]) if len(of) else False;ret=res and obs*dv[of[0]]>=bar;gain=bool((dv[known]>=bar).any());loss=bool((dv[known]<=-bar).any());switchf=bi>0 and first==1 and firsts[-1]==-1;switcha=bi>0 and first==-1 and firsts[-1]==1;firsts.append(first);o[k,side,rel,pos,pr,l,h,bi]+=[1,first==1,first==-1,first==0,obs==1,obs==-1,obs==0,obs==1 and res,obs==-1 and res,obs==1 and ret,obs==-1 and ret,gain and loss,dv[known].max(),-dv[known].min(),gain,loss,switchf,switcha,obs!=0 and not res]
 return o,e

def main(m):
 q=R.raw(m);gap=np.r_[0,np.cumsum(np.diff(q['t'])>2000,dtype='i4')].astype('i4');rows=[];entry=[];qa=[]
 for c in R.CF+['source']:
  f,s,r,nver=A.source_or_frozen(m,c,q,gap);p=prov(m,c,f,s);ix=np.random.default_rng(1212+m).choice(len(f),min(60,len(f)),replace=False);a,e=calc(q,f[ix],s[ix],r[ix],p[ix]);b,ee=check(q,gap,f[ix],s[ix],r[ix],p[ix]);np.testing.assert_array_equal(a,b);np.testing.assert_array_equal(e,ee);out,et=calc(q,f,s,r,p);qa.append(dict(month=m,config=c,paths=len(f),verified=nver,strict=int(et[:,:,1].sum()),sample=len(ix),aggregate_cells=a.size+e.size));
  for k,side,rel,pos,pr,l,h,bi in np.argwhere(out[...,0]>0):rows.append(dict(month=m,config=c,age=AGE[k],side=side,rel=rel-1,positive=pos,provenance=pr,lat=1000*l,horizon=H[h],bar=BAR[bi],**dict(zip(NAMES,out[k,side,rel,pos,pr,l,h,bi]))))
  for pr,side in np.argwhere(et[...,0]>0):entry.append(dict(month=m,config=c,provenance=pr,side=side,**dict(zip(EN,et[pr,side]))))
  print(m,c,len(f),int(out[...,0].sum()),flush=True)
 for nm,ls in [('atlas',rows),('entry',entry),('qa',qa)]:pd.DataFrame(ls).to_csv(D/f'{nm}_{m}.csv',index=False)
 files=[D/f'{nm}_{m}.csv' for nm in ['atlas','entry','qa']];(D/f'complete_{m}.json').write_text(json.dumps({p.name:R.sha(p) for p in files}));print('SEALED',m,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
