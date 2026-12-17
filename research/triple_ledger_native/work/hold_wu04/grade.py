"""Whole-account grade, then a separate absolute maximum profit teacher.
No teacher observations are returned to trading or used to fabricate cash."""
import numpy as np,json,ctypes as C,sys
from pathlib import Path
D=Path(__file__).resolve().parent;W=D.parent
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);P=C.c_void_p;I=C.c_int
lib=C.CDLL(str(D.parent/'hold_wu03/absolute_profit_teacher.so'));lib.absolute_profit.argtypes=[P,I,P,I,P];lib.absolute_profit.restype=None
def account(q,f,o,st):
 u=o[:,14]==1;ix=np.flatnonzero(u);v=o[ix,5];units=o[ix,16];e=o[ix,1];s=ix%2;ff=f[ix//2];assert np.array_equal(v,units*np.where(s,q['b'][ff]-q['a'][e]-2,q['b'][e]-q['a'][ff]-2));assert v.sum()==round(st[0]-50000)
 age=q['t'][e]-q['t'][ff];out=dict(admitted=int((o[:,0]==1).sum()),settled=len(ix),winners=int((v>0).sum()),losers=int((v<0).sum()),flat=int((v==0).sum()),net_cents=int(v.sum()),gross_profit_cents=int(v[v>0].sum()),gross_loss_cents=int(-v[v<0].sum()),max_drawdown_pct=float(st[4]),high_dollar_15_30=int(((age>=15000)&(age<=30000)&(v>=150*units)).sum()),side={})
 for sd in (0,1):
  a=v[s==sd];out['side'][str(sd)]=dict(settled=len(a),winners=int((a>0).sum()),losers=int((a<0).sum()),net_cents=int(a.sum()))
 return out
def main(path):
 z=np.load(path);n=int(path.stem.split('_')[1]);m=int(path.name[1:3]);q=np.memmap(W/'runtime/tl_range05_scratch/raw'/f'month{m:02}.bin',Q,'r')[:n];f=np.ascontiguousarray(z['fills'],'i4');o=z['orders'];sel=z['journal'][:,7]
 t=np.empty((len(f),11),'i4');lib.absolute_profit(q.ctypes.data,len(q),f.ctypes.data,len(f),t.ctypes.data)
 # independently reconcile each actual cash; shadow teacher is offline only.
 ix=np.flatnonzero(np.isin(sel,[0,1])&(t[:,10]>=0));s=sel[ix].astype(int);r=np.arange(len(ix));pp=t[ix][:,[5,7]];actual=o[2*ix+s];complete=actual[:,14]==1;correct=pp[r,s]>=pp[r,1-s];pmax=pp.max(1)
 res=dict(whole_account=account(q,f,o,z['account']),original_corrective_account=account(q,f,z['corrective_orders'],z['corrective_account']),shadow_teacher=dict(matured_selected_pairs=len(ix),best_direction_correct=int(correct.sum()),high_dollar_possible=int((pmax>=150).sum()),best_direction_correct_high_dollar=int((correct&(pmax>=150)).sum()),settled_matched=int(complete.sum()),absolute_maximum_only=True),scope='one chronological native replay; actual and original corrective accounts use genuine executable quote outcomes; teacher label-only.')
 # Retain all original outputs; do not modify earlier checkpoint.
 np.savez_compressed(D/(path.stem+'_absolute_teacher.npz'),fill=f,selected=sel,teacher=t)
 (D/(path.stem+'_grade.json')).write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]))
