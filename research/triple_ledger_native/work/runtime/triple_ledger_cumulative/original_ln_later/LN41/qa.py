from develop import *
from broad_eval import B
import time

def scalar(q,i,s):
 e=q[i];end=np.searchsorted(q['t'],e['t']+30000,side='right');p=q[i+1:end];
 if not len(p):return None
 if p['t'][-1]!=e['t']+30000 and (end==len(q) or q['t'][end]-p['t'][-1]>2000):return None
 if np.max(np.diff(np.r_[e['t'],p['t']]))>2000:return None
 v=p['b']-e['a'] if s==1 else e['b']-p['a'];best=int(np.argmax(v));out=[]
 for j,L in enumerate([50,100]):
  ix=np.flatnonzero(abs(v)>=L);out.append((int(np.sign(v[ix[0]])) if len(ix) else 0,int(v[ix[0]]) if len(ix) else int(v[-1])))
 return int(v[-1]),int(v[best]),int(min(v.min(),e['b']-e['a'])),i+1+best,out

def main():
 rng=np.random.default_rng(4105);check=[];gaps=[];pins={}
 for m in range(1,10):
  a,x,y=load(m);q=np.memmap(U/f'month{m:02}.bin',Q,'r');valid=(y['valid']==1).all(1)&(a[:,2]-a[:,1]<=2000);ix=rng.choice(np.flatnonzero(valid),300,replace=False)
  for i in ix:
   for k,s in enumerate([1,-1]):
    v=scalar(q,int(a[i,0]+1),s);z=y[i,k];assert v is not None and v[:4]==(z['mark'],z['mfe'],z['mae'],z['best_ord']);assert v[4][0][0]==z['first'][1] and v[4][1][0]==z['first'][2];assert np.isclose(v[4][0][1]/100,marks(y[i:i+1],1)[0,k]) and np.isclose(v[4][1][1]/100,marks(y[i:i+1],2)[0,k])
  # Independent adverse-at-entry sensitivity. Same sample population and same benchmark, no outcome feedback.
  for name in ['base','vote3','clean_1.0','broad_1.0']:
   d=pd.read_csv(R/f'{name}_{m:02}.csv.gz');f=d.fill_quote_ordinal.to_numpy('i8');s=d.side.to_numpy('i4');k=np.empty(len(f),K);k['ord']=f;k['side']=s;k.tofile(W/'qa_key.bin');subprocess.run(['/tmp/ln40/grade',str(U/f'month{m:02}.bin'),str(W/'qa_key.bin'),str(W/'qa_y.bin')],check=True);z=np.fromfile(W/'qa_y.bin',Y);t=d.decision_time_msc.to_numpy('i8');ft=d.fill_time_msc.to_numpy('i8');v=(z['valid']==1)&(ft-t<=2000);sp=q['a'][f]-q['b'][f];
   for bn,b in [('all',v),('cal',v&(t//DAY%5==0)&(t%DAY>=120000)&(ft%DAY<DAY-32000)),('diag',v&(t//DAY%5==1)&(t%DAY>=120000)&(ft%DAY<DAY-32000))]:
    gaps.append(dict(month=m,policy=name,block=bn,eligible=int(b.sum()),spread_ge50=int((b&(sp>=50)).sum()),first50=int((b&(z['first'][:,1]==1)).sum()),first50_initial_spread=int((b&(sp<50)&(z['first'][:,1]==1)).sum()),spread_ge100=int((b&(sp>=100)).sum()),first100=int((b&(z['first'][:,2]==1)).sum()),first100_initial_spread=int((b&(sp<100)&(z['first'][:,2]==1)).sum())))
  check.append(dict(month=m,scalar_direction_paths=600));pins[f'/tmp/ln35/month{m:02}.bin']=hashlib.sha256((U/f'month{m:02}.bin').read_bytes()).hexdigest();pins[f'/tmp/ln40/native{m:02}.bin']=hashlib.sha256(Path(f'/tmp/ln40/native{m:02}.bin').read_bytes()).hexdigest()
 pd.DataFrame(gaps).to_csv(R/'entry_spread_sensitivity.csv',index=False)
 # End-to-end quote-prefix perturbation: both engines, exact decision records.
 prefix=[]
 for m in [1,5,9]:
  q=np.memmap(U/f'month{m:02}.bin',Q,'r');n=140000;cut=100000;x=q[:n].copy();x.tofile(W/'qa_original.bin');x['a'][cut:]+=10000;x['b'][cut:]+=10000;x.tofile(W/'qa_perturbed.bin')
  for mode,model,adapter,th in [('union',str(ROOT/'LN36/results/portable'),str(R/'portable'),-0.15966415405273438),('broad',str(R/'portable'),'all',-0.15893936157226562)]:
   zz=[]
   for src in ['original','perturbed']:
    subprocess.run([str(W/'replay'),str(W/f'qa_{src}.bin'),str(W/f'qa_{src}_out.bin'),model,adapter,str(th),'-1',mode],check=True,stderr=subprocess.DEVNULL);a=np.fromfile(W/f'qa_{src}_out.bin',B);zz.append(a[a['ord']<cut]);
   assert np.array_equal(*zz);prefix.append(dict(month=m,mode=mode,observations=len(zz[0]),prefix_equal=True))
 (R/'qa.json').write_text(json.dumps(dict(scalar=check,prefix=prefix,cache_sha256=pins),indent=2));print('QA',check,prefix,flush=True)
if __name__=='__main__':main()
