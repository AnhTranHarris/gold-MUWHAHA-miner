from develop39 import *
from forensic39 import load,structures
# Fit only on the population where the forensic relationship was observed: actual native LN36 admissions.
# No new candidate timestamps, no altered volume. Paired directional outcomes are OFFLINE labels.
D=[];sizes=[9,144];ct=[np.zeros(k) for k in sizes];su=[np.zeros(k) for k in sizes];sq=[np.zeros(k) for k in sizes]
A0=np.dtype([('t','<i8'),('ord','<i8'),('fill','<i8'),('side','<i4'),('score','<f4')]);
for m in range(1,10):
 f,p,h=load(m);ix=np.flatnonzero(f.source=='36');f=f.iloc[ix].reset_index(drop=True);p=p[ix];h=h[ix];a=np.fromfile(f'/tmp/ln36/ord{m:02}.bin',A0);assert len(a)==len(f) and np.array_equal(a['ord']-1,f.ord) and np.array_equal(a['side'],f.side)
 s=a['side'];z=structures(p,h,s,f.spread.to_numpy());rec=np.digitize(z['reclaim'],[-.08,.08]);trend=np.digitize(z['trend5'],[-.1,.1]);k0=rec*3+trend;k1=k0*16+(z['pull']>.05).astype('i4')*8+(z['trend15']>0).astype('i4')*4+(z['activity_ratio']>1.1).astype('i4')*2+(z['relative_spread']<1).astype('i4');y=np.fromfile(f'/tmp/ln36/ordy{m:02}.bin','f4').reshape(len(a),2,8)/100.;v=.6*y[:,:,3]+.4*y[:,:,5];d=.5*(v[np.arange(len(a)),(s<0).astype('i4')]-v[np.arange(len(a)),(s>0).astype('i4')]);valid=f.valid.to_numpy();ca=valid&(f.block==0);aa=ca&(a['t']//DAY//5%2==0);bb=ca&~aa;di=valid&(f.block==1);fit=aa&np.isfinite(d);w=np.clip(d[fit],-4,4)
 for i,k in enumerate([k0,k1]):ct[i]+=np.bincount(k[fit],minlength=sizes[i]);su[i]+=np.bincount(k[fit],weights=w,minlength=sizes[i]);sq[i]+=np.bincount(k[fit],weights=w*w,minlength=sizes[i]);
 r=pd.read_csv(U/f'ref{m:02}.csv').sort_values('entry_time_msc',kind='stable');rt=r.entry_time_msc.to_numpy('i8');rs=np.where(r.side=='BUY',1,-1).astype('i1');D.append((m,a,y,k0,k1,aa,bb,di,ca,rt,rs))
mean0=su[0]/np.maximum(1,ct[0]);prior=float(su[0].sum()/ct[0].sum());p0=(su[0]+300*prior)/(ct[0]+300);p1=(su[1]+150*np.repeat(p0,16))/(ct[1]+150);se0=np.sqrt(np.maximum(0,sq[0]/np.maximum(1,ct[0])-mean0**2)/np.maximum(1,ct[0]));mean1=su[1]/np.maximum(1,ct[1]);se1=np.sqrt(np.maximum(0,sq[1]/np.maximum(1,ct[1])-mean1**2)/np.maximum(1,ct[1]));
(R/'fixed_direction_tables.json').write_text(json.dumps(dict(fit_n=int(ct[0].sum()),basic=p0.tolist(),full=p1.tolist(),count_basic=ct[0].tolist(),count_full=ct[1].tolist(),se_basic=se0.tolist(),se_full=se1.tolist()),indent=2))
# One conservative confidence margin per challenger. Select on B, not diag. Hold entry timestamps fixed.
variants=[('ln36',0,1e6),('basic',0,0),('proxy',1,0),('proxy_margin',1,.03),('proxy_confident',1,.06)];rows=[]
for name,lev,margin in variants:
 for m,a,y,k0,k1,aa,bb,di,ca,rt,rs in D:
  k=k0 if lev==0 else k1;prob=(p0 if lev==0 else p1)[k];count=ct[lev][k];se=(se0 if lev==0 else se1)[k];flip=(prob+se<-margin)&(count>=100);s=a['side']*np.where(flip,-1,1);v=y[np.arange(len(a)),(s<0).astype('i4')];
  for bn,b in [('all',np.ones(len(a),bool)),('calA',aa),('calB',bb),('cal',ca),('diag',di)]:
   ok=b&np.isfinite(v).all(1);rm=np.ones(len(rt),bool) if bn=='all' else ((rt%DAY>=120000)&(rt%DAY<DAY-32000)&((rt//DAY%5==1) if bn=='diag' else (rt//DAY%5==0)));rm&=(rt//DAY//5%2==(0 if bn=='calA' else 1)) if bn in ['calA','calB'] else True;mp=match(a['fill'][b],s[b],rt[rm],rs[rm]);rows.append(dict(policy=name,month=m,block=bn,proposals=int(b.sum()),eligible=int(ok.sum()),flips=int((b&flip).sum()),matches=int((mp>=0).sum()),sum30=float(v[ok,3].sum(dtype='f8')),sumbar=float(v[ok,5].sum(dtype='f8'))))
df=pd.DataFrame(rows);df.to_csv(R/'fixed_direction_monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');g['mean30']=g.sum30/g.eligible;g['meanbar']=g.sumbar/g.eligible;g['combined']=.6*g.mean30+.4*g.meanbar;g.to_csv(R/'fixed_direction_summary.csv');print(g[['proposals','flips','matches','mean30','meanbar','combined']].to_string(),flush=True)
