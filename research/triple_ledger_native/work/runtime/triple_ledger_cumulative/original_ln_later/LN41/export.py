from develop import *
def export_all():
 r=[];(R/'portable').mkdir(exist_ok=True);rng=np.random.default_rng(4107)
 for p in sorted(R.glob('*.txt')):
  md=lgb.Booster(model_file=str(p));forest=[]
  for v in md.dump_model()['tree_info']:
   ns=[]
   def walk(n):
    i=len(ns);ns.append(None)
    if 'leaf_value'in n:ns[i]=(-1,0,0,0,n['leaf_value'])
    else:
     assert n['decision_type']=='<=' and n['missing_type']!='Zero';l=walk(n['left_child']);r=walk(n['right_child']);ns[i]=(n['split_feature'],l,r,int(n['default_left']),float(n['threshold']))
    return i
   walk(v['tree_structure']);forest.append(ns)
  dst=R/'portable'/f'{p.stem}.forest'
  with dst.open('w') as out:
   out.write(f'{md.num_feature()} {len(forest)} 1 0\n')
   for ns in forest:out.write(f'{len(ns)}\n');out.writelines(' '.join(map(str,n))+'\n' for n in ns)
  if p.stem.startswith('broad'):
   from broad import readb
   a,x,y=readb(5);xx=np.ascontiguousarray(x[rng.choice(len(a),4000,replace=False)])
  else:
   a,x,y=load(5);xx=augment(x[rng.choice(len(a),2000,replace=False)]);xx=np.ascontiguousarray(xx[:,70:] if p.stem=='control' else xx)
  xx.tofile(W/'qa_x.bin');v=np.frombuffer(subprocess.check_output(['/tmp/ln35/portable',str(dst),str(W/'qa_x.bin')]),'f8');err=float(np.max(abs(v-md.predict(xx,num_threads=4))));assert err<1e-8;r.append(dict(model=p.stem,trees=len(forest),rows=len(xx),maxerror=err))
 pd.DataFrame(r).to_csv(R/'portable_qa.csv',index=False);print(r,flush=True)
if __name__=='__main__':export_all()
