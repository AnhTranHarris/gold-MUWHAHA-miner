from posterior import *

def export(m,path):
 d=m.dump_model();assert d['objective'].startswith('binary sigmoid:1');trees=[]
 for tree in d['tree_info']:
  nodes=[]
  def walk(n):
   i=len(nodes);nodes.append(None)
   if 'leaf_value' in n:nodes[i]=(-1,0,0,0,n['leaf_value'])
   else:
    assert n['decision_type']=='<=' and n.get('missing_type') in ('None','NaN','Zero');assert n.get('missing_type')!='Zero','zero-as-missing not supported';left=walk(n['left_child']);right=walk(n['right_child']);nodes[i]=(n['split_feature'],left,right,int(n['default_left']),float(n['threshold']))
   return i
  assert walk(tree['tree_structure'])==0;trees.append(nodes)
 with path.open('w') as f:
  f.write(f'{m.num_feature()} {len(trees)}\n')
  for tr in trees:
   f.write(f'{len(tr)}\n')
   for n in tr:f.write(' '.join(str(v) for v in n)+'\n')

def main():
 z=np.load(U/'meta05.npz');n=6000;t=z['t'][:n];p=z['base'][:n];q=np.memmap(Q/'month05.bin',DT,'r');i=np.searchsorted(q['t'],t,side='right')-1;bid=q['b'][i];ask=q['a'][i];c=np.empty(n,CD);c['t']=t;c['p']=p;c.tofile(W/'portable_c.bin');q[:i[-1]+1].tofile(W/'portable_q.bin');path=W/'portable_f.bin';
 with path.open('wb') as o:subprocess.run([str(W/'corrective'),str(W/'portable_q.bin'),str(W/'portable_c.bin')],stdout=o,check=True)
 x=np.fromfile(path,'f4').reshape(n,F);b=basefeat(t,p);sample={}
 for mode,mix in [('economic',0),('weighted',1)]:sample[mode]=np.column_stack([b,x[:,np.arange(F).reshape(-1,2,9)[:,mix,:].ravel()]])
 for tag,windows in [('',(15000,120000)),('fast',(5000,30000))]:
  raw=np.memmap(W/f'raw{tag}05.bin',RAW,'r',shape=(len(z['t']),3))[:n];pv=np.load(W/f'postscore{tag}05.npy')[:n];entry=np.ascontiguousarray(raw['entry']);ready=np.ascontiguousarray(raw['ready']);price=np.stack([raw['b'],raw['a']],axis=-1);val=np.stack([raw[k] for k in ('end','mfe','mae','u')],axis=2);sample['posterior'+tag]=np.column_stack([b,state(t,p,entry,ready,price,val,pv,bid,ask,*windows)]);sample['adjudicator'+tag]=adjud_features(t,p,raw[:,1],1,0)
 subprocess.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror',str(P/'portable_infer.cpp'),'-o',str(W/'portable_infer')],check=True);(R/'portable').mkdir(exist_ok=True);receipts=[]
 for f in sorted(R.glob('*.txt')):
  mode=f.stem.rsplit('_fold',1)[0] if '_fold' in f.stem else f.stem[:-1];x=sample[mode].astype('f4');m=lgb.Booster(model_file=str(f));out=R/'portable'/f'{f.stem}.forest';export(m,out);x.tofile(W/'portable_x.bin');data=subprocess.check_output([str(W/'portable_infer'),str(out),str(W/'portable_x.bin')]);v=np.frombuffer(data,'f8');u=m.predict(x,num_threads=3);err=float(np.max(np.abs(u-v)));assert len(v)==n and err<1e-8,(f.name,err);receipts.append(dict(model=f.name,trees=m.num_trees(),features=m.num_feature(),rows=n,max_error=err));print(receipts[-1],flush=True)
 (R/'portable_qa.json').write_text(json.dumps(receipts,indent=2));
 for f in W.glob('portable_*.bin'):f.unlink()
if __name__=='__main__':main()
