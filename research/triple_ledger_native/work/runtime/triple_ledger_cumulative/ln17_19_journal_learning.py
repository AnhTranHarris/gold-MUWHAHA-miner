"""Original LN17/18/19 learner populations and deferred fold transport.
No training, no changes to scanner mathematics, selection or active authority.
Original source scanner determines labels, sampling weights and hash sequence.
Native journal proves label availability independently of the sparse path receiver.
"""
from pathlib import Path
from functools import partial
import ast, tempfile
import numpy as np
from ln17_25_connection import W,O,quotes,run
from ln26_28_native_population import window

SRC=O/'LN17_LN19'
SPECS={17:('ln17_recipient_tap',616,'fit.py','train',('neutral','fibonacci','uniform'),'grade.py','gridscore',('prior','neutral','fibonacci','uniform')),
       18:('ln18_recipient_tap',754,'fit_kernel.py','ktrain',('event_kernel','kernel_only'),'grade_kernel.py','kscore',('event_kernel','kernel_only')),
       19:('ln19_recipient_tap',754,'graph_fit.py','ktrain',('additive','graph'),'grade_graph.py','gscore',('additive','graph'))}

def dtype(width):
    return np.dtype([('y','<i4'),('w','<i4'),('on','<i4'),('bar','<i4'),('x','<f4',(width,))])

def nearest(ref,f):
    """Original forward-on-tie nearest reference contract in C++ scanners."""
    if not len(ref): return np.full(len(f),-1,'i8')
    t=ref[:,2];j=np.searchsorted(t,f,'right');a=np.maximum(j-1,0);b=np.minimum(j,len(t)-1)
    # The scanner advances across equal-time ties to the last such reference.
    k=np.where(abs(t[b]-f)<=abs(t[a]-f),b,a)
    return np.searchsorted(t,t[k],'right')-1

class LN1719JournalLearning:
    def __init__(self,journal,lane_map):
        self.j=journal;self.q=journal.q;self.routes={ast.literal_eval(x['key']):tuple(x['teacher']) for x in lane_map};self.books={};self.fit_called=False

    def connect(self):
        counts={}
        with tempfile.TemporaryDirectory(dir=W.parent) as tmp:
            root=Path(tmp);qfile=root/'q.gz';quotes(self.q,qfile)
            for b in range(3):
                ref=self.j.references(b);p=root/f'book{b}.txt';np.savetxt(p,ref[:,:5],fmt='%d');self.books[b]={};counts[str(b)]={}
                for n,(exe,width,*_) in SPECS.items():
                    # Original scanner requires at least one reference. Never invent one.
                    d=dtype(width);packed=np.dtype([('t','<i8'),('fill','<i8'),*d.descr])
                    # LN19 graph_fit.py reads the original LN18 ktrain population.
                    a=self.books[b][18]['rows'] if n==19 else (run(exe,[qfile,'train',p],packed) if len(ref) else np.empty(0,packed))
                    t,f=a['t'],a['fill'];y=a['y'];k=nearest(ref,f)
                    expected=np.zeros(len(a),'i4');hit=(k>=0)&(abs(ref[k,2]-f)<=1000) if len(ref) else np.zeros(len(a),bool)
                    if hit.any():expected[hit]=np.where(ref[k[hit],4]>0,1,2)
                    # Match the original scanner, including nearest later tie and multiplicity.
                    if not np.array_equal(y,expected): raise ValueError(f'LN{n} source label disagreement')
                    assert np.array_equal(a['w'],np.where(y>0,4,64))
                    # The original on label checks (decision+1001ms, decision+5000ms].
                    # Require completeness of both entry and onset intervals, including maturity.
                    known,ready=window(self.j,b,np.minimum(f-1000,t+1001),np.maximum(f+1000,t+5000))
                    onset=np.searchsorted(ref[:,2],t+5000,'right')>np.searchsorted(ref[:,2],t+1001,'left')
                    assert np.array_equal(a['on'].astype(bool),onset)
                    known &= (t<f)&np.isfinite(a['x']).all(1)
                    self.books[b][n]={'rows':a,'known':known,'maturity_ms':ready,'refs':ref}
                    counts[str(b)][str(n)]={'sampled':len(a),'positive':int((known&(y>0)).sum()),'negative':int((known&(y==0)).sum()),'unknown':int((~known).sum())}
        return {'books':counts,'recipient_origins':len(self.routes),'recipient_lanes':len({k[0] for k in self.routes}),'fit_called':False,'full_native_population_qualified':False,'mechanisms':list(SPECS)}

    def read(self,key,n,cutoff):
        b,s=self.routes[key];p=self.books[b][n];m=p['known']&(p['maturity_ms']<cutoff)
        # Original three-class learning requires both directions. Separate own/peer
        # recipient identities are retained, not used to change original targets.
        return dict(book=b,recipient=key,source_side=s,rows=p['rows'][m],maturity_ms=p['maturity_ms'][m],fit_ready=False)

    def prepare_fold(self,key,n,month,*,frontier):
        """Original packed monthly input and exact script invocation descriptors.
        Jan-Apr fit only. No invocation here, nor automatic promotion.
        """
        if month not in (1,2,3,4):return {}
        p=self.read(key,n,frontier);a=p['rows'];d=dtype(SPECS[n][1]);out=np.empty(len(a),d)
        for field in d.names:out[field]=a[field]
        _,_,script,prefix,variants,*_=SPECS[n]
        return {v:dict(recipient=key,book=p['book'],month=month,source_script=SRC/script,argv=(v,),input_filename=f'{prefix}{month:02}.bin',rows=out,required_months=(1,2,3,4),fit_ready=False,requires_isolated_book_side_workspace=True) for v in variants}

    def prepare_calibration(self,key,n,month,*,decision,fill,scores,independent_bank,frontier):
        """Original May grading file contract, with independent future bank required.
        Preserve grading code/threshold search; do not invoke it or use frozen scores
        as independently learned predictions. Full month authorization is separate.
        """
        if month!=5:raise ValueError('original calibration month is May')
        if not independent_bank:raise ValueError('independent prior-fit bank required')
        b,_=self.routes[key];_,_,_,_,_,script,prefix,names=SPECS[n]
        decision=np.asarray(decision,'i8');fill=np.asarray(fill,'i8');scores=np.asarray(scores,'f4')
        if scores.shape!=(len(fill),2*len(names)) or len(decision)!=len(fill) or np.any(decision>=fill) or np.any(fill>=frontier) or not np.isfinite(scores).all():raise ValueError('invalid source score domain')
        if np.any(scores<0) or np.any(scores.reshape(-1,len(names),2).sum(2)>1.000001):raise ValueError('invalid source probability domain')
        d=np.dtype([('decision','<i8'),('t','<i8'),('p','<f4',(2*len(names),))]);a=np.empty(len(fill),d);a['decision']=decision;a['t']=fill;a['p']=scores
        ref=self.j.references(b);return dict(recipient=key,source_script=SRC/script,argv=('5',),score_filename=f'{prefix}05.bin',score_rows=a,target_filename='target_05.txt',targets=ref[ref[:,5]<frontier,:5],fit_ready=False,requires_complete_may_population=True)
