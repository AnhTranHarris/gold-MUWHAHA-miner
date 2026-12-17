"""R132 source-exact, read-only pretraining connection. No fit or authority change.
Recreate original source gate inputs from pinned REAL quotes, immutable packed
anchor/parent identities and original compiled scanners. Distinct from Actual
settlement and strict virtual trade-book outcomes.
"""
from pathlib import Path
import ast, hashlib, inspect, json, subprocess, tempfile
import numpy as np
from scipy.linalg import solve
from v9_source import load
from v20_source import OriginalV20, ROOT, COLS
from v17_source import D
from verify_v19 import S
from v12_book_inputs import ro
import ctypes as C
SRC=ROOT/'original_v20'; RAW=ROOT.parent/'tl_range05_scratch/raw'
QT=np.dtype([('t','i8'),('b','i4'),('a','i4')])

def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def pins(p):return {Path(x.split(maxsplit=1)[1].strip()).name:x.split()[0] for x in p.read_text().splitlines() if x.strip()}
def require(p,expected):
    if sha(p)!=expected:raise ValueError(f'original source hash mismatch: {p}')
def decode(z,key):
    n=len(z['f']);a=np.unpackbits(z[key],axis=1,count=n);c=a[0]+2*a[1]+4*a[2];side=np.where(c,(c.astype('i4')-1)%2,-1).astype('i1');stage=np.where(c,(c.astype('i4')-1)//2,-1).astype('i1');return side,stage

class R132Source:
    def __init__(self,raw=RAW):
        self.raw=Path(raw);self.ref=OriginalV20();self.fit=load(SRC/'research.py',{'fit','basis'},dict(solve=solve))['fit'];self.fit_signature=inspect.signature(self.fit)
        self.rawpins=pins(SRC/'RAW_QUOTES.sha256');self.regpins=pins(SRC/'REGIME.sha256');self.archivepins=pins(SRC/'SHA256SUMS')
        self.router=C.CDLL(str(ROOT/'v20_router.so'));self.router.route.argtypes=[C.c_int]+[C.c_void_p]*7;self.router.route.restype=None
        # Execute the original calibration block, without executing main/fit.
        main=next(a for a in ast.parse((SRC/'research.py').read_text()).body if isinstance(a,ast.FunctionDef) and a.name=='main')
        cal=next(a for a in ast.walk(main) if isinstance(a,ast.If) and ast.unparse(a.test)=='m >= 4' and any(isinstance(b,ast.Name) and b.id=='th1' for b in ast.walk(a)))
        fn=ast.FunctionDef(name='calibrate',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg=k) for k in ('m','mode','prev')],kwonlyargs=[],kw_defaults=[],defaults=[]),body=ast.parse('th0=th1=np.inf').body+[cal]+ast.parse('return th0,th1').body,decorator_list=[])
        scope={'np':np};exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),str(SRC/'research.py'),'exec'),scope);self.calibrate=scope['calibrate']
    def route(self,q,d,el,offers):
        n=d.shape[1];o=np.empty(n,'i1');st=np.empty(n,'i1');v=[np.ascontiguousarray(d,'i4'),np.ascontiguousarray(q['t']),np.ascontiguousarray(offers,'i1'),np.ascontiguousarray(el,'u1'),np.ones(d.shape,'f4'),o,st];self.router.route(n,*[x.ctypes.data for x in v]);return o,st
    def restore(self,m,scratch):
        m=int(m);scratch=Path(scratch);scratch.mkdir(parents=True,exist_ok=True);qp=self.raw/f'month{m:02}.bin';require(qp,self.rawpins[qp.name]);pack=SRC/f'packed{m}.npz';require(pack,self.archivepins[pack.name]);q=np.memmap(qp,QT,'r')
        with np.load(pack,allow_pickle=False) as a:
            f=a['f'];expected_d=np.vstack([f-1,f-1+a['delta'].astype('i4')]);p=np.column_stack([decode(a,f'{mode}_parent')[0] for mode in (0,1)]);expected=[decode(a,f'{mode}_R132_serial_wait') for mode in (0,1)]
        if not (np.all(np.diff(f)>0) and f[0]>0 and f[-1]<len(q)):raise ValueError('original anchor identity')
        # Only the source scanner's consumed identity fields are reconstructed.
        # Optional length argument prevents testing placeholder row labels; all
        # stage targets are independently computed from the authentic quotes.
        rows=np.zeros(len(f),D);rows['f']=f;rows['dt']=q['t'][f-1];rows['t']=q['t'][f];rp=scratch/f'm{m}.rows';rows.tofile(rp)
        prefix=scratch/f'm{m}.haz';regp=scratch/f'm{m}.reg';haz=scratch/'hazard';regime=scratch/'regime';subprocess.run(['g++','-O3','-std=c++17',str(SRC/'hazard.cpp'),'-o',str(haz)],check=True);subprocess.run(['g++','-O3','-std=c++17',str(ROOT/'original_v17/regime.cpp'),'-o',str(regime)],check=True);subprocess.run([str(haz),str(rp),str(qp),str(prefix),str(len(q))],check=True);subprocess.run([str(regime),str(rp),str(qp),str(regp)],check=True);require(regp,self.regpins[regp.name]);reg=np.memmap(regp,'f4','r',shape=(len(f),84));zs=[np.memmap(str(prefix)+f'.{k}',S,'r') for k in range(3)];d=np.stack([z['d'] for z in zs]);np.testing.assert_array_equal(d,expected_d);el=np.stack([z['eligible'] for z in zs]);j=np.flatnonzero((p>=0).any(1));pj=p[j];y=np.stack([np.column_stack([z['b'][j],z['s'][j]]) for z in zs]);v=np.stack([z['valid'][j]>0 for z in zs]);scores=np.zeros((3,len(j),3,2),'f4');gate=np.zeros((2,2,len(j),2),'f4');gx=np.empty((2,len(j),156),'f4');polstage=np.empty((2,len(j)),'i1');polside=polstage.copy()
        for k in range(3):
            for lo in range(0,len(j),40000):
                ix=j[lo:lo+40000];x=np.column_stack([zs[k]['x'][ix],reg[ix]]).astype('f4');sl=slice(lo,lo+len(ix))
                if k<2:gx[k,sl]=x
                if m>=2:
                    for col,cols in enumerate(COLS):
                        for side in (0,1):
                            g=self.ref.r['pred'](x[:,cols],self.ref.h[m][f'{k}_{col}_{side}']);scores[k,sl,col,side]=g[:,0]+.15*g[:,1]+.25*g[:,2]+.2*g[:,4]
                if k<2 and m>=3:
                    for mode in (0,1):gate[mode,k,sl]=self.ref.r['pred'](x,self.ref.g[m][f'{mode}_{k}'])
        ds=d[:,j];dt1=q['t'][ds[1]]-q['t'][ds[0]];ord1=ds[1]-ds[0];waits=[]
        for mode in (0,1):
            th0,th1=self.ref.c[m,mode].loc['R132_serial_wait'].to_numpy();pp=pj[:,mode];g=gate[mode];second=(g[1,:,0]+.25*g[1,:,1]>th1)&(pp>=0)&(dt1<1000)&(ord1<12);ks=np.where(second,2,1);s1=scores[1,:,2].argmax(1);s2=scores[2,:,2].argmax(1);sides=np.where(second,s2,s1);wait=(g[0,:,0]+.25*g[0,:,1]>th0)&(pp>=0);polstage[mode]=ks;polside[mode]=sides;offers=np.full(d.shape,-1,'i1');offers[0]=p[:,mode];offers[0,j[wait]]=-1
            for k in (1,2):
                hit=wait&(ks==k);offers[k,j[hit]]=sides[hit]
            o,st=self.route(q,d,el,offers);np.testing.assert_array_equal(o,expected[mode][0]);np.testing.assert_array_equal(st,expected[mode][1]);waits.append(dict(schedule=mode,wait=int(wait.sum()),second_wait=int((wait&second).sum()),stage1=int((st==1).sum()),stage2=int((st==2).sum())))
        out=dict(month=m,ids=j,origin=f[j]-1,p=pj,y=y,v=v,el=el[:,j],scores=scores,gx=gx,gate=gate,policy_side=polside,policy_stage=polstage,dt1=dt1,ordinal1=ord1,embargo=q['t'][ds[2]]<q['t'][-1]-35000,decision_ms=q['t'][ds],fill=ds+1,raw_sha256=self.rawpins[qp.name],regime_sha256=self.regpins[regp.name],pack_sha256=self.archivepins[pack.name],waits=waits,anchor_count=len(f),quote_count=len(q),last_ms=int(q['t'][-1]))
        return out
    def gate_jobs(self,target_month,prior,mode,*,domain='original_reference',teacher_side=None):
        if prior['month']!=target_month-1 or target_month<3 or mode not in (0,1):raise ValueError('original prior-month gate contract')
        pp=prior['p'][:,mode];py=prior['y'];pv=prior['v'];pe=prior['el'];ps=prior['scores'];sel1=ps[1,:,2].argmax(1);sel2=ps[2,:,2].argmax(1);old=np.maximum(pp,0);ix=np.arange(len(pp));jobs={}
        for k in (1,0):
            fromside=sel1 if k==1 else old;destside=sel2 if k==1 else prior['policy_side'][mode];deststage=np.full(len(pp),2) if k==1 else prior['policy_stage'][mode];destside=np.maximum(destside,0);ys=py[k,ix,fromside];yt=py[deststage,ix,destside];good=(pp>=0)&pv[k]&pv[deststage,ix]&(pe[k]>0)&(pe[deststage,ix]>0)&prior['embargo'];tar=np.column_stack([(yt>0).astype('f4')-(ys>0),np.clip((yt-ys)/100,-8,8)]).astype('f4');good &= True if teacher_side is None else (fromside==teacher_side);jobs[k]=(domain,self.fit_signature.bind(ro(prior['gx'][k,good]),ro(tar[good]),20200+10*target_month+mode*2+k,800),ro(prior['ids'][good]))
        return jobs
