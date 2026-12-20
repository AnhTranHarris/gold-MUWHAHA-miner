"""One predeclared hierarchical conditional disagreement specialist.
All earlier out-of-fit rows, separate BUY and SELL trees, separate economic and
correct-direction harm output coordinates. No August/September fit or sampling."""
import pathlib,sys,numpy as np,struct,json,time
from sklearn.tree import DecisionTreeRegressor
P=pathlib.Path(__file__).resolve().parent;M=64
def train(name,cutoff,months):
 scale=np.array([1/3,1,1,2,2,2],'f4')
 dt=np.dtype([('s','<i4'),('x','<f4',(M,)),('y','<f4',(6,))]);parts=[np.memmap(P/f'results/replay/m{m:02}.meta',mode='r',dtype=dt) for m in months];info=[]
 with open(P/f'meta_{name}.bin.tree','wb') as f:
  f.write(struct.pack('<q',cutoff))
  for s in range(2):
   n=sum(int(np.count_nonzero(a['s']==s)) for a in parts);X=np.empty((n,M),'f4');Y=np.empty((n,6),'f4');i=0
   for a in parts:
    for j in range(0,len(a),32768):
     z=a[j:j+32768];b=z[z['s']==s];X[i:i+len(b)]=b['x'];Y[i:i+len(b)]=b['y']*scale;i+=len(b)
   assert i==n
   model=DecisionTreeRegressor(max_depth=7,min_samples_leaf=2000,random_state=1624)
   model.fit(X,Y);t=model.tree_;k=t.node_count;f.write(struct.pack('<i',k))
   for j in range(k):
    val=np.asarray(t.value[j,:,0]/scale,dtype='f4');f.write(struct.pack('<iiif6fi',int(t.feature[j]),int(t.children_left[j]),int(t.children_right[j]),float(t.threshold[j]),*val,int(t.n_node_samples[j])))
   info.append(dict(side=s,rows=n,nodes=k,depth=t.max_depth));print('hierarchical meta',info[-1],flush=True);del X,Y,model
 (P/f'tree_{name}.json').write_text(json.dumps(dict(months=months,cutoff_ms=cutoff,all_rows=True,heads=info,depth=7,min_leaf=2000,predeclared_gate='mean gain > .02; direction rescue margin > max(.015,1.3*sqrt((rescue+damage)/(n/24))); zone rescue margin > max(.005,1.3*sqrt((rescue+damage)/(n/24))); zone rescue > 1.15*damage; profit proposal disagrees; independent research only'),indent=2))
if __name__=='__main__':train(sys.argv[1],int(sys.argv[2]),list(map(int,sys.argv[3:])))
