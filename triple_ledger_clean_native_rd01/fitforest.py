"""Side-specific nonlinear multi-target forest. Every valid training row is used,
no bootstrap subsampling; tree depth/leaf size fixed before evaluation.
The never-traded shadow surface and executable policy labels stay distinct.
"""
import pathlib,argparse,struct,json,time
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
F,E=324,12
def main():
 p=argparse.ArgumentParser();p.add_argument('--months',nargs='+',required=True);p.add_argument('--output',required=True);p.add_argument('--jobs',type=int,default=6);a=p.parse_args()
 root=pathlib.Path(__file__).parent
 arr=[np.memmap(root/'data'/f'm{m}.entry',dtype='<f4',mode='r').reshape(-1,F+2*E+1) for m in a.months]
 n=sum(len(x) for x in arr);X=np.empty((n,F),np.float32);Y=np.empty((n,2*E),np.float32);k=0
 for ar in arr:
  X[k:k+len(ar)]=ar[:,:F];Y[k:k+len(ar)]=ar[:,F:F+2*E];k+=len(ar)
 # Balance the evidence: peak, timely probabilities, destructive adversity and executable payoff.
 scales=np.array([3,1,1,1,1,3,1,3,1.25,1.25,1.25,1],np.float32)
 start=time.perf_counter();out=pathlib.Path(a.output)
 with out.open('wb') as f:
  f.write(struct.pack('<II',0x544C4632,5))
  for s in range(2):
   model=ExtraTreesRegressor(n_estimators=5,max_depth=9,min_samples_leaf=600,max_features=32,bootstrap=False,n_jobs=a.jobs,random_state=192+s)
   model.fit(X,Y[:,s*E:(s+1)*E]/scales)
   for est in model.estimators_:
    t=est.tree_;f.write(struct.pack('<I',t.node_count))
    dtype=np.dtype([('feat','<i4'),('left','<i4'),('right','<i4'),('threshold','<f4'),('value','<f4',(E,))])
    nodes=np.empty(t.node_count,dtype=dtype);nodes['feat']=t.feature;nodes['left']=t.children_left;nodes['right']=t.children_right;nodes['threshold']=t.threshold;nodes['value']=t.value[:,:,0]*scales
    nodes.tofile(f)
   print('trained side',s,'rows',n,'elapsed',time.perf_counter()-start,flush=True)
 meta={'months':a.months,'training_rows_each_side':n,'trees_per_side':5,'fit_s':time.perf_counter()-start,'bytes':out.stat().st_size,'depth':9,'min_samples_leaf':600,'bootstrap':False}
 out.with_suffix(out.suffix+'.json').write_text(json.dumps(meta,indent=2));print(meta)
if __name__=='__main__':main()
