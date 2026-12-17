import numpy as np, subprocess,json,pathlib
P=pathlib.Path(__file__).parent;out={}
for n in ['control_aux','frozen_aux','joint_aux','micro_control','micro_supervised']:
 if n.startswith('micro_'):
  a=np.load(P/f'{n}_fixture.npz');x=np.c_[a['x'],a['micro']];args=['./parity','control_aux.txt',n+'.txt']
 else:
  a=np.load(P/f'{n}_may_fixture.npz');x=a['x'];args=['./parity',n+'.txt']
 y=np.frombuffer(subprocess.check_output(args,input=np.ascontiguousarray(x,dtype='f4').tobytes()),dtype='f8').reshape(-1,2);err=np.max(abs(y-a['p']));assert err<3e-6,(n,err);out[n]=dict(rows=len(y),max_abs_error=float(err))
(P/'parity.json').write_text(json.dumps(out,indent=2));print(out)
