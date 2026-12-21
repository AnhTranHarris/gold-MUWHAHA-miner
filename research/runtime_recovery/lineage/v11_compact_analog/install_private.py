"""Apply the compact R46 patch only to a private staged copy of pinned source."""
from pathlib import Path
import hashlib
SOURCE_SHA='35863e1241fc30098b621871a918e2664965a524f2c25278740bef430795f3f2'
def install(private):
 p=Path(private)/'v11_source.py';orig=p.read_bytes()
 if hashlib.sha256(orig).hexdigest()!=SOURCE_SHA:raise RuntimeError('V11 original source changed')
 s=orig.decode()
 def replace(a,b):
  nonlocal s
  if s.count(a)!=1:raise RuntimeError('V11 patch contract changed: '+a[:60])
  s=s.replace(a,b)
 replace('from v10_source import ptr','from v10_source import ptr\nfrom compact_runtime import CompactAnalog, load_nonanalog')
 replace("self.analog=cl['Analog']()","self.analog=CompactAnalog(root)")
 replace("dict(np.load(root/f'model_{mode}_{m}.npz'))","load_nonanalog(root,mode,m)")
 replace("cd=self.r['codes_for'](tr);out=[]","cd=self.r['codes_for'](tr);out=[];analog_packet=self.analog.predict_pair(tr,m) if m>1 else None")
 replace("self.analog.pred(tr,(w['analog_x'],w['analog_y'],w['analog_norm'],w['analog_temp']))","analog_packet[mode]")
 replace("assert mz.shape[1]==75","assert mz.shape[1]==75\n   if m>1:self.analog.audit_route(mode,base,th,dirs,ad0,r,b,nd,gd,nn,aa,vv,gg,sc,cov,md,cons,newsc,win,cash,w['meta'],self.r,self.meta)")
 if p.is_symlink():p.unlink()
 p.write_text(s)
