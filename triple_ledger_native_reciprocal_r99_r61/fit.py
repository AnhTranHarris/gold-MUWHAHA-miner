"""Full-population role fit using independent BUY/SELL source-native geometry.
Shared Gram computation, distinct profit/loss targets and directional coefficients.
Historical source masks are not supplied to the native runner."""
import numpy as np, pathlib, subprocess, argparse,json,struct
P=pathlib.Path(__file__).resolve().parent; W=400;Y=20
def stat(m,raw):
 f=P/'results'/f'fit/m{m:02}.json'
 a=subprocess.Popen([str(P/'reciprocal'),'extract',str(pathlib.Path(raw)/f'month{m:02}.bin'),str(P/'r99_projection.bin'),str(f)],stdout=subprocess.PIPE)
 G=np.zeros((2,W,W),np.float64);B=np.zeros((2,W,Y),np.float64);n=0
 step=(2*W+2*Y)*4
 while True:
  v=a.stdout.read(step*4096)
  if not v:break
  if len(v)%step:raise ValueError('row')
  v=np.frombuffer(v,'<f4').reshape(-1,2*W+2*Y);x=v[:,:2*W].reshape(-1,2,W);y=v[:,2*W:].reshape(-1,2,Y);n+=len(x)
  # All valid pairs, economically weighted but never dropped.
  wt=np.sqrt(1+np.minimum(abs(y[:,0,0]-y[:,1,0])/5,2)).astype('f4')
  for s in range(2):
   z=np.ascontiguousarray(x[:,s]*wt[:,None]);target=np.ascontiguousarray(y[:,s]*wt[:,None]);G[s]+=z.T@z;B[s]+=z.T@target
 if a.wait():raise RuntimeError('extract')
 r=json.loads(f.read_text());assert r['valid']==n
 np.savez_compressed(P/'results'/f'fit/stats{m:02}.npz',G=G,B=B,n=n)
 print(m,r,flush=True)
def fit(ms,name,cutoff):
 p=[np.load(P/'results'/f'fit/stats{m:02}.npz') for m in ms];G=sum(z['G'] for z in p);B=sum(z['B'] for z in p);c=[]
 for s in range(2):
  reg=np.maximum(np.diag(G[s]),G[s,0,0]*.002)*.002
  reg[0]=G[s,0,0]*1e-7
  reg[239]=.01*G[s,0,0] # duplicate independent source intercept, stable identifiability
  c.append(np.linalg.solve(G[s]+np.diag(reg),B[s]).T)
 v=np.asarray(c,'<f4');assert np.isfinite(v).all()
 with open(P/name,'wb') as f:f.write(struct.pack('<q',cutoff));v.tofile(f)
 (P/(name+'.json')).write_text(json.dumps(dict(months=ms,rows=int(sum(z['n'] for z in p)),cutoff_ms=cutoff,source_domain='new native event union, original R99/R61 mathematical basis',shape=list(v.shape))))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stat',type=int);p.add_argument('--raw');p.add_argument('--fit',nargs='+',type=int);p.add_argument('--name');p.add_argument('--cutoff',type=int);a=p.parse_args()
 if a.stat:stat(a.stat,a.raw)
 if a.fit:fit(a.fit,a.name,a.cutoff)
