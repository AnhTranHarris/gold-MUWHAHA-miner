"""Grade FULL native months only; the absolute-profit teacher is created
after the native replay and never feeds the issuing runtime."""
from pathlib import Path
import argparse,ctypes as C,numpy as np,json,hashlib
D=Path(__file__).resolve().parent; W=D.parent/'runtime/tl_range05_scratch/raw'
Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);P=C.c_void_p;I=C.c_int
lib=C.CDLL(str(D/'teacher.so'));lib.teacher.argtypes=[P,I,P,I,P];lib.teacher.restype=I
def grade(folder,write=True):
 folder=Path(folder);r=json.loads((folder/'receipt.json').read_text());m=r['month']
 if not r['full_month'] or r['quotes']!=r['required_quotes']:raise ValueError('No partial populations or engineering checks may be graded')
 pins=json.loads((D/'nine_month_tapes.json').read_text());p=W/f'month{m:02}.bin'
 assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==pins[str(m)]['sha256']
 q=np.memmap(p,Q,'r');z=np.load(folder/'native.npz');f=np.ascontiguousarray(z['fills'],'i4');sel=z['journal'][:,7];o=z['orders'];y=np.empty((len(f),3),'i4')
 assert lib.teacher(q.ctypes.data,len(q),f.ctypes.data,len(f),y.ctypes.data)==1
 ix=np.flatnonzero((sel>=0)&(y[:,2]>=0));s=sel[ix];v=y[ix,s].astype('i8');best=y[ix,:2].max(1).astype('i8');unique=y[ix,0]!=y[ix,1]
 closed=np.flatnonzero(o[:,14]==1);sd=closed%2;ff=f[closed//2];e=o[closed,1];units=o[closed,16];real=o[closed,5]
 assert np.array_equal(real,units*np.where(sd,q['b'][ff]-q['a'][e]-2,q['b'][e]-q['a'][ff]-2))
 res=dict(month=m,mode=r['mode'],quote_sha256=pins[str(m)]['sha256'],quotes=len(q),native_offers=len(f),selected_proposals=int((sel>=0).sum()),admitted=int((o[:,0]==1).sum()),settled=len(closed),observed_actual_cash_cents=int(real.sum()),strict_labeled_selected=len(ix),unknown_selected=int((sel>=0).sum())-len(ix),unique_best_denominator=int(unique.sum()),max_profit_correct=int((unique&(v==best)).sum()),attainable_peak_cents=int(v.sum()),teacher_peak_cents=int(best.sum()),high_150=int((v>=150).sum()),high_300=int((v>=300).sum()),high_500=int((v>=500).sum()))
 if write:
  np.savez_compressed(folder/'teacher_full.npz',fill=f,selected=sel,teacher=y)
  (folder/'grade_full.json').write_text(json.dumps(res,indent=2)+'\n')
 return res
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('folders',nargs='+');args=a.parse_args();data=[grade(f) for f in args.folders];print(json.dumps(data,indent=2))
