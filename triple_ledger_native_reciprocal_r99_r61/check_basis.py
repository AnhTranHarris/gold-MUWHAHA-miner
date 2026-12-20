from pathlib import Path
import ast,numpy as np,json
P=Path(__file__).resolve().parent;src=P.parent/'runtime/triple_ledger_cumulative'
def funcs(p,names,e):
 t=ast.parse(p.read_text());z=[a for a in t.body if isinstance(a,ast.FunctionDef) and a.name in names];exec(compile(ast.Module(body=z,type_ignores=[]),str(p),'exec'),e);return e
g=np.fromfile(P/'r99_projection.bin','<f4');v=funcs(src/'original_r99/original_r99_research.py',{'basis'},dict(np=np,A=g[:-48].reshape(158,48),phase=g[-48:]));r=funcs(src/'original_r99/original_r61_research.py',{'basis','quality'},dict(np=np))
d=np.fromfile(P/'results/qc/basis.bin',dtype=np.dtype([('m','<i4',(4,)),('x','<f4',(140,)),('dc','<f4',(2,80)),('w','<f4',(60,)),('b','<f4',(2,400)),('p','<f4',(2,4))]));m=d['m'];srcmask=m[:,1];primary=m[:,2];reason=m[:,3];mask=np.zeros((len(m),2),'i4')
for s in range(2):
 leg=(srcmask>>(8+6*s))&63;mask[:,s]=((primary&1)!=0)|(((primary&2)!=0)|((srcmask&(1<<21))!=0)).astype(int)<<1|((reason&1)!=0).astype(int)<<2|((reason&2)!=0).astype(int)<<3|((srcmask>>(2+3*s))&7)<<4|((leg&7)!=0).astype(int)<<7|((leg&56)!=0).astype(int)<<8|((srcmask&(1<<20))!=0).astype(int)
errors=[];pe=[];z=np.load(src/'original_v12/heads_1_6.npz');valid=reason!=0
for s in range(2):
 b99=v['basis']({'x':d['x'],'mask':mask},s);b61=r['basis'](d['dc'],d['w'],reason,s);errors.append([float(abs(b99-d['b'][:,s,:239]).max()),float(abs(b61-d['b'][:,s,239:]).max())]);l=b61@z[f'{s}_probe'];t=l.copy()
 for k in range(4):
  i=reason==k;t[i]=.45*l[i]+.55*(b61[i]@z[f'{s}_local'][k])
 a=b61@z[f'{s}_actual'];q=np.column_stack([r['quality'](l),r['quality'](t),r['quality'](a),np.clip(b61@z[f'{s}_virtual'],0,1)])
 pe.append(float(abs(q[valid]-d['p'][valid,s]).max()) if valid.any() else None)
assert max(max(e) for e in errors)<2e-5 and all(e is not None and e<2e-5 for e in pe),(errors,pe)
out=dict(rows=len(m),r99_and_r61_basis_max_abs_error=errors,r61_frozen_output_max_abs_error=pe,raw_event_rows=int(valid.sum()),new_R99_mask_domain=True);(P/'results/qc/basis_parity.json').write_text(json.dumps(out));print(out)
