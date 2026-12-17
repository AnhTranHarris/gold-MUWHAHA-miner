"""Original PLERCI04–07 quote-clock reference engines. They never submit an
order to the protected engine; each invocation is an isolated reference account.
"""
from plerci_recovery_connection import *
from h04_pretraining import original_defs
from plerci_cliff_connection import delay_vector
F=C.c_double
POL=original_defs(R/'replay_next.py',(),('POL',),{})['POL']
init=original_defs(S/'replay_shock.py',('init',),(),dict(np=np))['init']

def load_engine(mixed):
    lib=C.CDLL(str(W/f'plerci04_07_{"mixed" if mixed else "fixed"}_original.so'));lib.stream.argtypes=[P,I,I,P,P,I]+[P]*8+[I,I,I,P,P,P]+[P]*4+[F,F,F,I,I,I];lib.stream.restype=None;return lib

def select_schedule(z,e):
    """One original predicted side per offer, NOT retrospective oracle side.
    Preserve exact CSR event rows and original frozen scores."""
    f=np.asarray(z['f']);s=np.asarray(z['s']);chosen=np.asarray(z['chosen']);assert len(f)==2*len(chosen) and np.array_equal(f[::2],f[1::2]) and np.array_equal(s,np.tile(np.array([0,1],'i1'),len(chosen)))
    ix=2*np.arange(len(chosen))+chosen;assert np.array_equal(s[ix],chosen)
    def rows(a,off,keys):
        lengths=np.diff(a[off])[ix];idx=np.concatenate([np.arange(a[off][i],a[off][i+1]) for i in ix]);b={k:np.ascontiguousarray(a[k][idx]) for k in keys};b[off]=np.r_[0,np.cumsum(lengths)].astype('i4');return b
    a={**rows(z,'off7',['j7','ch7']),**rows(z,'off9',['j9','score9','pred9','mask9'])};b=rows(e,'off',['j','kind','p']);b['p']=np.ascontiguousarray(b['p'][:,:60],'f4');return np.ascontiguousarray(f[ix]),np.ascontiguousarray(s[ix]),a,b,ix

class RecoveryPolicyReference:
    """Callable source-exact stress adapter. Separate account per scenario;
    results are not transferable Actual/Profit/Loss balances. No ranking/promotion."""
    def __init__(self,q,z,e,month):
        self.q=q;self.month=month;self.f,self.s,self.z,self.e,self.native_ids=select_schedule(z,e);cal=pd.read_csv(S/f'shock_cal_{month:02}.csv').iloc[0];self.weight=float(e['weight']);self.buffer=float(e['buffer']);assert self.weight==float(cal.loss_weight) and self.buffer==float(cal.gap_buffer)
        self.prior_mean=0. # unused by original stream_next/stream_mixed decision path
        self.fixed=load_engine(False);self.mixed=load_engine(True)
    def run(self,mode,lat,risk,*,cap):
        q,f,s,z,a=self.q,self.f,self.s,self.z,self.e;n=len(q);assert mode in dict(POL).values() and lat in (0,250,1000,-2)
        st=init(cap);o=np.zeros((len(f),16),'i8');o[:,1:5]=-1;d=np.zeros(36,'i8');lib=self.mixed if lat<0 else self.fixed
        lib.stream(ptr(q),n,n,ptr(f),ptr(s),len(f),*[ptr(z[k]) for k in ('off7','j7','ch7','off9','j9','score9','pred9','mask9')],2,lat,risk,ptr(st),ptr(o),ptr(d),*[ptr(a[k]) for k in ('off','j','kind','p')],self.prior_mean,self.weight,self.buffer,mode,risk,int(f[0]))
        # A prefix may end with pending positions: never synthesize their closure.
        u=o[:,14].astype(bool);r=o[u];j=r[:,1];ff=f[u];ss=s[u];rq=r[:,2];rt=r[:,3];delay=delay_vector(q,ff,ss,lat);expected=np.maximum(np.searchsorted(q['t'],np.where(rq<0,np.maximum(rt+1,rt+delay),rt+delay),'left'),rq+1)
        assert np.array_equal(j,expected) and np.array_equal(r[:,5],np.where(ss,q['b'][ff]-q['a'][j]-2,q['b'][j]-q['a'][ff]-2)) and np.all(j>ff)
        assert int(o[:,5].sum())==round(st[0]-cap*100) and d[17]==len(f) and d[19]==(o[:,15]==1).sum()
        return dict(out=o,state=st,diag=d,delay=delay_vector(q,f,s,lat),known=u,provenance='isolated-original-policy-reference')
    def interfaces(self):
        return {name:dict(mode=mode,latencies=(0,250,1000,-2),function=self.run,authority=False) for name,mode in POL}
