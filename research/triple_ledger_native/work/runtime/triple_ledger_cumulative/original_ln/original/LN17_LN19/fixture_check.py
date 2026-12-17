import numpy as np,subprocess,json
r={};a=np.load('fixtures.npz')
for n in ['neutral','fibonacci','uniform','event_kernel','kernel_only','additive','graph']:
 x=np.ascontiguousarray(a['x'][:,:616] if n in ['neutral','fibonacci','uniform'] else a['x'],dtype='f4');exe='graph_parity' if n in ['additive','graph'] else 'parity';q=np.frombuffer(subprocess.check_output(['./'+exe,n+'.txt',str(x.shape[1])],input=x.tobytes()),'<f8').reshape(-1,2);err=float(np.max(abs(q-a[n])));assert err<(2e-6 if exe=='graph_parity' else 1e-10),(n,err);r[n]={'rows':len(x),'max_abs_error':err}
print(json.dumps(r,indent=2))
