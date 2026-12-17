"""Lossless decision bundle compression. Three bitplanes encode WAIT/BUY/SELL at each stage."""
from pathlib import Path
import numpy as np,sys
O=Path(__file__).resolve().parent
def pack(src,dst):
 z=np.load(src);f=z['f'];d=z['d'];n=len(f);delta=d[1:]-d[0];assert np.array_equal(d[0],f-1);assert np.all((delta>=0)&(delta<=12));save={'f':f,'delta':delta.astype('u1')};keys=[k[:-2] for k in z.files if k.endswith('_i')]
 for k in keys:
  c=np.zeros(n,'u1');i=z[k+'_i'];c[i]=z[k+'_k']*2+z[k+'_s']+1;save[k]=np.packbits((c[None,:]>>np.arange(3,dtype='u1')[:,None])&1,axis=1)
 np.savez_compressed(dst,**save);b=np.load(dst);r=decode(b);assert set(r)==set(z.files);assert all(np.array_equal(r[k],z[k]) for k in z.files);return len(keys)
def decode(z):
 f=z['f'];n=len(f);d=np.vstack([f-1,f-1+z['delta'].astype('i4')]);out={'f':f,'d':d}
 for k in z.files:
  if k in ('f','delta'):continue
  a=np.unpackbits(z[k],axis=1,count=n);c=a[0]+2*a[1]+4*a[2];i=np.flatnonzero(c).astype('i4');out[k+'_i']=i;out[k+'_s']=((c[i]-1)%2).astype('i1');out[k+'_k']=((c[i]-1)//2).astype('i1')
 return out
if __name__=='__main__':
 mode=sys.argv[1];total=0
 for prefix in ('','paired_'):
  for m in range(1,10):
   src=O/f'{prefix}decisions{m}.npz';dst=O/f'{prefix}packed{m}.npz'
   if mode=='pack':total+=pack(src,dst)
   elif mode=='unpack':np.savez_compressed(src,**decode(np.load(dst)))
   else:raise ValueError(mode)
 print('lossless verified model-month streams',total)
