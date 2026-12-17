import pathlib,sys,tempfile,subprocess,io,numpy as np,pandas as pd
P=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'LN43'));from prepare import Q
P=pathlib.Path(__file__).resolve().parent;W=P.parent/'raw';rows=[]
for m in range(1,10):
 q=np.memmap(W/f'month{m:02}.bin',Q,'r');start=len(q)//2;v=np.array(q[start:start+15000]);t=v['t'];b=v['b'];a=v['a'];i=np.arange(1,len(v)-1);f=i+1;db=b[i]-b[i-1];da=a[i]-a[i-1];side=np.sign(db+da);typ=np.select([(db!=0)&(da==0),(db==0)&(da!=0),db.astype('i8')*da>0,db.astype('i8')*da<0],[0,1,2,3],4);session=(t[i]%86400000)//28800000;fillable=(side!=0)&(t[f]-t[i]<=2000);nb=b[f]-b[i];na=a[f]-a[i];cross=np.where(typ==0,na,np.where(typ==1,nb,nb+na));nextmid=side*(nb+na)/200.
 with tempfile.TemporaryDirectory() as tmp:
  p=pathlib.Path(tmp)/'sample.bin';v.tofile(p);native=pd.read_csv(io.StringIO(subprocess.check_output([str(P/'tape45'),str(p)]).decode()))
 for h in [1,3]:
  due=t[f]+h*1000;e=np.maximum(f+1,np.searchsorted(t,due));safe=np.minimum(e,len(v)-1);good=fillable&(e<len(v))&(t[safe]-due<=500);mid=side*((b[safe]+a[safe])-(b[f]+a[f]))/200.;net=np.where(side==1,b[safe]-a[f],b[f]-a[safe])/100.-.02
  for s in range(3):
   for k in range(5):
    g=(session==s)&(typ==k);z=g&fillable;w=g&good;rr=native[(native.session==s)&(native.type==k)&(native.horizon==h)].iloc[0];d=dict(n=g.sum(),fillable=z.sum(),follow=(z&(side*cross>0)).sum(),against=(z&(side*cross<0)).sum(),next_changed=(z&(cross!=0)).sum(),nextmid=nextmid[z].sum(),postn=w.sum(),postup=(w&(mid>0)).sum(),postdown=(w&(mid<0)).sum(),postmid=mid[w].sum(),net=net[w].sum());assert all(np.isclose(float(rr[j]),val,atol=1e-7,rtol=0) for j,val in d.items()),(m,s,k,h,d,rr)
 rows.append(dict(month=m,quotes=len(v),transitions=len(i),aggregate_cells=30,values_checked=330))
pd.DataFrame(rows).to_csv(P/'tape_qa.csv',index=False);print(pd.DataFrame(rows).to_string(index=False))
