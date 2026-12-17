"""Preserve R1's distinct heads and labels; stream identical original 128-feature prefix."""
import ctypes as C, os, numpy as np
from r2_accel import lib, P, I
lib.r2_label_view.argtypes=[P,I,I,P,P];lib.r2_label_view.restype=I
class R1:
 def __init__(self,scan):
  self.feature=scan.aovl_r1_feature;self.label=scan.aovl_r1_label
  self.h=lib.r2_create();self.scratch=np.empty(228,'f4')
  self.stats=dict(features=0,feature_parity=0,labels=0,label_parity=0,fallback=0)
 def __del__(self):
  if self.h:lib.r2_free(self.h)
 def features(self,p,n,out):
  if n<2:return self.feature(p,n,out)
  r=lib.r2_next(self.h,p,n,self.scratch.ctypes.data)
  if r!=1:
   if r==-1:lib.r2_free(self.h);self.h=lib.r2_create()
   self.stats['fallback']+=1;return self.feature(p,n,out)
  C.memmove(out,self.scratch.ctypes.data,128*4);self.stats['features']+=1
  if os.getenv('TL_R1_PARITY')=='1':
   ref=np.empty(128,'f4');assert self.feature(p,n,ref.ctypes.data)==1
   np.testing.assert_array_equal(self.scratch[:128],ref,err_msg=f'R1 {n}');self.stats['feature_parity']+=1
  return 1
 def labels(self,p,n,f,out,meta):
  r=lib.r2_label_view(p,n,f,out,meta);self.stats['labels']+=1
  if os.getenv('TL_R1_PARITY')=='1':
   ref=np.empty(24,'f4');mr=np.empty(2,'i4')
   assert self.label(p,n,f,ref.ctypes.data,mr.ctypes.data)==r
   if r:
    np.testing.assert_array_equal(np.ctypeslib.as_array((C.c_float*24).from_address(out)),ref)
    np.testing.assert_array_equal(np.ctypeslib.as_array((C.c_int32*2).from_address(meta)),mr)
   self.stats['label_parity']+=1
  return r
def install(ns):
 scan=ns['scan'];r=R1(scan);scan.aovl_r1_feature=r.features;scan.aovl_r1_label=r.labels;return r.stats
