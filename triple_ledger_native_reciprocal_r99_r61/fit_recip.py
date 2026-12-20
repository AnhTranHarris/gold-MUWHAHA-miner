"""Learn Actual from genuine observed diagnostic settlements, and conditionally
forecast side-switch benefit/damage on the complete earlier out-of-fit stream."""
import pathlib,numpy as np,sys,struct,json
P=pathlib.Path(__file__).resolve().parent;W=400;M=64
def fit(paths,name,cutoff):
 aG=np.zeros((2,W,W),'d');aB=np.zeros((2,W,3),'d');mG=np.zeros((2,M,M),'d');mB=np.zeros((2,M,6),'d');actual=np.zeros(2,'i8');meta=np.zeros(2,'i8')
 for m in paths:
  a=np.memmap(P/f'results/replay/m{m:02}.act',mode='r',dtype=np.dtype([('s','<i4'),('y','<f4',(3,)),('x','<f4',(W,))]));b=np.memmap(P/f'results/replay/m{m:02}.meta',mode='r',dtype=np.dtype([('s','<i4'),('x','<f4',(M,)),('y','<f4',(6,))]))
  for start in range(0,len(a),4096):
   z=a[start:start+4096]
   for s in range(2):
    u=z[z['s']==s];x=np.ascontiguousarray(u['x']);y=np.ascontiguousarray(u['y']);aG[s]+=x.T@x;aB[s]+=x.T@y;actual[s]+=len(x)
  for start in range(0,len(b),8192):
   z=b[start:start+8192]
   for s in range(2):
    u=z[z['s']==s];x=np.ascontiguousarray(u['x']);y=np.ascontiguousarray(u['y']);mG[s]+=x.T@x;mB[s]+=x.T@y;meta[s]+=len(x)
  print('chronological rows',m,len(a),len(b),flush=True)
 def solve(G,B,n,m):
  c=[]
  for s in range(2):
   if n[s]<100:c.append(np.zeros(B.shape[1:],'d').T);continue
   reg=np.maximum(np.diag(G[s]),n[s]*.002)*(.025 if m else .01);reg[0]=n[s]*1e-6
   if not m:reg[239]=n[s]*.01
   z=np.linalg.solve(G[s]+np.diag(reg),B[s]).T;c.append(z)
  c=np.asarray(c,'<f4');assert np.isfinite(c).all();return c
 np.savez_compressed(P/'results'/f'fit/cooperation_{name}_stats.npz',aG=aG,aB=aB,mG=mG,mB=mB,actual=actual,meta=meta)
 with open(P/f'actual_{name}.bin','wb') as f:f.write(struct.pack('<qii',cutoff,*[int(v>=100) for v in actual]));solve(aG,aB,actual,False).tofile(f)
 with open(P/f'meta_{name}.bin','wb') as f:f.write(struct.pack('<q',cutoff));solve(mG,mB,meta,True).tofile(f)
 (P/f'cooperation_{name}.json').write_text(json.dumps(dict(months=paths,cutoff_ms=cutoff,actual_selected_settlements=actual.tolist(),out_of_fit_meta_rows=meta.tolist())))
if __name__=='__main__':
 fit(list(map(int,sys.argv[3:])),sys.argv[1],int(sys.argv[2]))
 if sys.argv[1]=='febjunjul':
  from fit_tree import train
  train(sys.argv[1],int(sys.argv[2]),list(map(int,sys.argv[3:])))
