"""Independent original V8 driver month-boundary fixture; synthetic, not market replay."""
import os,ctypes as C,numpy as np,tempfile,subprocess,json
from pathlib import Path
W=Path(__file__).resolve().parent;P=C.c_void_p;I=C.c_int;ptr=lambda x:x.ctypes.data
R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('g','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True);U=np.dtype([('side','<i4'),('score','<f4'),('actual','<f4'),('virt','<f4')]);rng=np.random.default_rng(8026);n=32;d=int(np.datetime64('2026-02-01T00:00:00','ms').astype('i8'));r=np.zeros(2*n,R);r['dt']=np.r_[d-n*10000+np.arange(n)*10000,d+np.arange(n)*10000];r['t']=r['dt']+100;r['f']=np.arange(1,2*n+1);r['valid']=1;r['g']=[0,4,60,133,171];r['y']=rng.integers(-180,200,(2*n,2));r['p']=rng.uniform(.1,.9,(2*n,12));p=rng.uniform(-.4,.9,(2*n,12)).astype('f4');p[:n]=0;x=rng.uniform(-1,1,(2*n,72)).astype('f4');base=[]
for j in range(4):
 b=np.zeros(2*n,U);b['side']=(np.arange(2*n)+j)%2;b['side'][::13]=-1;b['score']=rng.uniform(-1,1,2*n);base.append(b)
call=lambda lib,fn,k:(lambda f:(setattr(f,'argtypes',[P]*k+[I,P]),setattr(f,'restype',I),f)[2])(getattr(C.CDLL(str(W/lib)),fn))
router=call('v8_router.so','aovl8_router_received',3);expert=call('v8_experts.so','aovl8_experts_received',7);count=0
names=['R25_joint','R25_conservative','R26_raw','R27_dual','R28_adaptive','R28_cash','R29_expert_reliable','R29_expert_cash']
with tempfile.TemporaryDirectory() as temp:
 T=Path(temp);root=str(T)+'/';(T/'broad_run').mkdir();env=dict(os.environ,AOVL8_INPUT_ROOT=root,AOVL8_MONTHS='2')
 # Only replace the original driver's hardcoded file root with this isolated test directory.
 for f in ('router','experts'):
  src=(W/f'v8_{f}_original.cpp').read_text().replace('/tmp/aovl7/',root);(T/f'{f}.cpp').write_text(src);subprocess.run(['g++','-O2','-std=c++17','-I'+str(W),str(T/f'{f}.cpp'),'-o',str(T/f)],check=True)
 for mode in (0,1):
  for m in range(2):
   i=slice(m*n,(m+1)*n);r[i].tofile(T/f'input{m+1}.bin');p[i].tofile(T/f'p{mode}_{m+1}.bin');x[i].tofile(T/f'm{m+1}.feat');s=T/'broad_run' if mode else T
   for name,b in zip(['R19_tree','R17_actual','R18_virtual','R20_deferral'],base):b[i].tofile(s/f'm{m+1}_{name}.bin')
  for f in ('router','experts'):subprocess.run([str(T/f),root,root,str(mode)],env=env,check=True,stdout=subprocess.DEVNULL)
  exp=np.column_stack([np.concatenate([np.fromfile(T/f'm{m}_{name}.bin',U) for m in (1,2)]).view('i4').reshape(-1,4) for name in names])
  for k in range(1,2*n+1):
   out=np.zeros(32,'f4');assert router(ptr(r),ptr(p),ptr(base[0]),k,ptr(out));assert expert(ptr(r),ptr(p),ptr(x),*[ptr(b) for b in base],k,ptr(out[24:]));z=out.view('i4').copy();z[::4]=out[::4].astype('i4');np.testing.assert_array_equal(z,exp[k-1]);count+=len(z)
print(json.dumps(dict(status='pass',scope='synthetic two-month source fixture, original standalone drivers with only file-root relocation',coordinates=count,months=2,schedules=2,fit_called=False),indent=2))
