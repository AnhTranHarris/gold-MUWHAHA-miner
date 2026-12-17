"""Source-only two-month boundary fixture; no market performance or training claims."""
import ctypes as C, numpy as np, tempfile, subprocess, json
from pathlib import Path
W=Path(__file__).resolve().parent;P=C.c_void_p;I=C.c_int;ptr=lambda x:x.ctypes.data
R=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('g','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True)
U=np.dtype([('side','<i4'),('score','<f4'),('actual','<f4'),('virt','<f4')]);rng=np.random.default_rng(7701)
# timestamps 10 minutes either side of month boundary, not a trading replay
n=64;dt0=int(np.datetime64('2026-02-01T00:00:00','ms').astype('i8'));r=np.zeros(n*2,R);r['dt']=np.r_[dt0-640000+np.arange(n)*10000,dt0+np.arange(n)*10000];r['t']=r['dt']+100;r['f']=np.arange(1,2*n+1);r['valid']=1;r['sel']=1;r['p']=rng.uniform(.1,.9,(2*n,12));r['g']=[0,4,60,133,171];r['y']=rng.integers(-180,200,(2*n,2));r['base_side']=r['p'][:,0]>.5
h=rng.uniform(.1,.9,(2*n,14)).astype('f4');b=rng.uniform(.1,.9,(2*n,14)).astype('f4');p=np.zeros(2*n,U);p['side']=np.arange(2*n)%2;p['score']=np.where(p['side'],.7,-.7);q=p.copy();q['side']=1-p['side'];q['score']=-p['score'];x=rng.uniform(-1,1,(2*n,54)).astype('f4')
call=lambda lib,fn,argc: (lambda f:(setattr(f,'argtypes',[P]*argc+[I,P]),setattr(f,'restype',I),f)[2])(getattr(C.CDLL(str(W/lib)),fn))
v6=call('v6_policy.so','aovl6_policy_received',2);v6old=call('v6_policy_singlemonth.so','aovl6_policy_received',2);v7=call('v7_policy.so','aovl7_policy_received',5);v7old=call('v7_policy_singlemonth.so','aovl7_policy_received',5)
a=np.zeros(64,'f4');a0=a.copy();z=np.zeros(96,'f4');z0=z.copy();assert v6(ptr(r),ptr(x),len(r),ptr(a));assert v6old(ptr(r[n:]),ptr(x[n:]),n,ptr(a0));np.testing.assert_array_equal(a,a0)
assert v7(ptr(r[:n]),ptr(h[:n]),ptr(b[:n]),ptr(p[:n]),ptr(q[:n]),n,ptr(z));assert v7old(ptr(r[:n]),ptr(h[:n]),ptr(b[:n]),ptr(p[:n]),ptr(q[:n]),n,ptr(z0));np.testing.assert_array_equal(z,z0)
assert v7(ptr(r),ptr(h),ptr(b),ptr(p),ptr(q),len(r),ptr(z));names=['R17_actual','R18_virtual','R19_ridge','R19_tree','R19_joint','R20_dual_memory','R20_deferral','R20_deferral_cash','R21_broad_matched','R21_broad_cash','R21_dynamic','R21_dynamic_broad']
with tempfile.TemporaryDirectory() as temp:
 T=Path(temp);out=[]
 for mode,heads,parent in [(0,h,p),(1,b,q)]:
  for m in range(2):
   i=slice(m*n,(m+1)*n);r[i].tofile(T/f'input{m+1}.bin');heads[i].tofile(T/f'heads{m+1}.bin');parent[i].tofile(T/f'parent{m+1}.bin');q[i].tofile(T/f'broad{m+1}.bin')
  subprocess.run([str(W/'v7_router_original'),str(T)+'/',str(T)+f'/mode{mode}_','2'],check=True,stdout=subprocess.DEVNULL)
  for name in names:
   v=np.fromfile(T/f'mode{mode}_m2_{name}.bin',U)[-1];out.extend([v['side'],v['score'],v['actual'],v['virt']])
 np.testing.assert_array_equal(z,np.array(out,'f4'))
print(json.dumps(dict(status='pass',fixture='synthetic source month-boundary control, not trading grade',v6_reset_coordinates=64,v7_single_month_coordinates=96,v7_cross_month_coordinates=96,original_router_variants=24,gradient_updates=False),indent=2))
