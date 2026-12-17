import pathlib,lightgbm as lgb,sys
P=pathlib.Path(__file__).parent; M=P/'models'
def export(p):
 b=lgb.Booster(model_file=str(p));d=b.dump_model();out=[];out.append(f"{len(d['tree_info'])} {int(d['objective'].startswith('binary'))}")
 for t in d['tree_info']:
  nodes=[]
  def rec(n):
   i=len(nodes);nodes.append(None)
   if 'leaf_value' in n:nodes[i]=(-1,0,0,n['leaf_value'])
   else:
    assert n['decision_type']=='<=';a=rec(n['left_child']);c=rec(n['right_child']);nodes[i]=(n['split_feature'],a,c,n['threshold'])
   return i
  rec(t['tree_structure']);out.append(str(len(nodes)));out.extend(f'{f} {a} {c} {v:.17g}' for f,a,c,v in nodes)
 p.with_suffix('.forest').write_text('\n'.join(out)+'\n')
if __name__=='__main__':
 for p in sorted(M.glob(sys.argv[1] if len(sys.argv)>1 else '*.txt')):export(p)
