"""LN02_R1 additive reconstruction, NOT original LN02 code or weights.
Original documented families: marked renewal, autonomous rollout/contrastive
recognition, prospective time/direction forecasting, probabilistic latent state.
Shared LN13/LN14 geometry transport is a new R1 design choice. No orders, fitting
or calibration occur in capture; original parent source and models are untouched.
"""
from pathlib import Path
import json, tempfile
import numpy as np
from ln14_r1_connection import LANES, Month as GeometryMonth
from ln26_28_native_population import window

# Newly specified R1 settings, not asserted to be the unrecovered LN02 settings.
# Five horizons are documented in subsequent LN06–08 research, adopted here.
H=np.array([250,1000,3000,10000,30000],dtype='i8')
LOOKBACK=16
GAP=120000
LATENT=8
WIDTH=112
MARKS=4
FAMILIES=('marked_renewal','autonomous_rollout_contrastive','prospective_time_direction','probabilistic_latent_state')


def capture(journal,geometry,cutoff):
    a=geometry.arrays; q=journal.q[:cutoff]; t=q['t']; d=a['decision_ms']; f=a['fill_ms']; n=len(d)
    if geometry.proof['frontier_ms']!=int(journal.q['t'][cutoff-1]) or np.any(f>=t[-1]):
        raise ValueError('geometry and journal frontier mismatch')
    ids=a['ordinal']; assert np.array_equal(t[ids],d)
    # Market trajectory auxiliary is not Actual trade economics. Use observed
    # quote path, strictly witnessed horizons and original 2s max-gap rule.
    gap=np.r_[0,np.cumsum(np.diff(t)>2000)]; marks=np.zeros((n,len(H),MARKS),'f4')
    market_known=np.zeros((n,len(H)),bool); market_ready=np.full((n,len(H)),-1,'i8')
    for h,ms in enumerate(H):
        end=d+ms; witness=np.searchsorted(t,end,'right'); j=np.minimum(witness,len(t)-1); e=np.maximum(ids,np.minimum(witness-1,len(t)-1)); k=(witness<len(t))&(gap[j]==gap[ids])&(t[j]<t[-1]);
        market_known[:,h]=k; market_ready[k,h]=t[j[k]]
        # Signed executable quote movement, spread change, quote count;
        # no assumption of traded volume. Physical scale is cents.
        marks[:,h,0]=(q['b'][e].astype('i8')-q['b'][ids])/100
        marks[:,h,1]=(q['a'][e].astype('i8')-q['a'][ids])/100
        marks[:,h,2]=((q['a'][e]-q['b'][e])-(q['a'][ids]-q['b'][ids]))/100
        marks[:,h,3]=np.log1p(e-ids)
    marks[~market_known]=0
    arrays=dict(ordinal=ids,decision_ms=d,fill_ms=f,market_marks=marks,market_known=market_known,market_ready=market_ready)
    counts={}
    for b in range(3):
        ref=journal.references(b); rt=ref[:,2]; k,ready=window(journal,b,f,f+H[-1]);k &= (ready>=0)&(ready<t[-1]);
        ix=np.searchsorted(rt,f,'left'); hit=np.zeros(n,bool); sign=np.zeros(n,'i1'); delay=np.zeros(n,'i8')
        if len(rt):
            j=np.minimum(ix,len(rt)-1); hit=(ix<len(rt))&(rt[j]<=f+H[-1]); sign[hit]=ref[j[hit],4];delay[hit]=rt[j[hit]]-f[hit]
            # Simultaneous conflicting reference marks are ambiguous, not BUY or SELL.
            nxt=np.minimum(j+1,len(rt)-1); conflict=hit&(nxt!=j)&(rt[nxt]==rt[j])&(ref[nxt,4]!=ref[j,4]);k &= ~conflict
        # Event occurs at one interval; stay at earlier intervals; after first
        # event censor. Separate orientation for each independent side bank.
        y=np.full((n,2,len(H)),-1,'i1'); interval=np.searchsorted(H,delay,'left')
        for s,side in enumerate((1,-1)):
            for h in range(len(H)):
                y[k&(~hit|(interval>h)),s,h]=0
                sel=k&hit&(interval==h);y[sel,s,h]=np.where(sign[sel]==side,1,2)
        arrays[f'book{b}_hazard']=y;arrays[f'book{b}_ready']=np.where(k,ready,-1)
        counts[str(b)]={'known':int(k.sum()),'event':int((k&hit).sum()),'no_event':int((k&~hit).sum()),'buy':int((k&hit&(sign==1)).sum()),'sell':int((k&hit&(sign==-1)).sum())}
    proof=dict(schema='LN02_R1',month=geometry.proof['month'],complete_month=geometry.proof['complete_month'],frontier_ms=int(t[-1]),rows=n,lanes=len(LANES),families=FAMILIES,book_counts=counts,market_mark_rows=int(market_known.sum()),fit_called=False,authority_changed=False,original_equivalence=False)
    return arrays,proof


def publish(journal,geometry_path,cutoff,destination):
    g=GeometryMonth.load(geometry_path);a,p=capture(journal,g,cutoff)
    np.savez_compressed(destination,proof=json.dumps(p),**a)
    return p


def load(path,geometry_path):
    g=GeometryMonth.load(geometry_path)
    with np.load(path,allow_pickle=False) as z:
        p=json.loads(str(z['proof'])); a={k:z[k] for k in z.files if k!='proof'}
    if p['schema']!='LN02_R1' or p['fit_called'] or p['authority_changed'] or p['month']!=g.proof['month'] or p['frontier_ms']!=g.proof['frontier_ms']:raise ValueError('history identity')
    for key in ('ordinal','decision_ms','fill_ms'):
        if not np.array_equal(a[key],g.arrays[key]):raise ValueError('source row identity')
    n=len(a['ordinal']);f=a['fill_ms'];d=a['decision_ms']
    for b in range(3):
        y=a[f'book{b}_hazard'];r=a[f'book{b}_ready'];k=np.any(y>=0,axis=(1,2))
        if y.shape!=(n,2,len(H)) or not np.isin(y,[-1,0,1,2]).all() or np.any(k!=(r>=0)) or np.any(r[k]<f[k]) or np.any(r[k]>=p['frontier_ms']):raise ValueError('book target maturity')
    m=a['market_known'];r=a['market_ready']
    if np.any(m!=(r>=0)) or np.any(r[m]>=p['frontier_ms']) or np.any(m&(r<=d[:,None]+H)) or not np.isfinite(a['market_marks']).all():raise ValueError('market mark maturity')
    return g,a,p


def fit_plan(months,lane,*,diagnostic=False):
    if lane not in LANES:raise ValueError('recipient/teacher identity')
    months=list(months);nums=[p['month'] for _,_,p in months]
    if nums!=sorted(set(nums)) or not nums or any(x not in (1,2,3,4) for x in nums):raise ValueError('chronological development split')
    if not diagnostic and (nums!=[1,2,3,4] or not all(p['complete_month'] for _,_,p in months)):raise ValueError('complete Jan-Apr required')
    if any(p['frontier_ms']>=b[1]['decision_ms'][0] for (_,_,p),b in zip(months,months[1:])):raise ValueError('overlapping months')
    b,s=lane[2:];return dict(lane=lane,families=FAMILIES,fit_callable=fit_bank,counts=[{'month':p['month'],'known':int((a[f'book{b}_hazard'][:,s]>=0).sum()),'own':int((a[f'book{b}_hazard'][:,s]==1).sum()),'opposite':int((a[f'book{b}_hazard'][:,s]==2).sum()),'market':int(a['market_known'].sum())} for _,a,p in months],fit_called=False)


def context(x,t,ids):
    """Causal fixed-length sequence plus valid mask, not padded observations.
    Gap reset and elapsed-time channel. Only observations at or before ids.
    """
    x=np.asarray(x,'f4');t=np.asarray(t,'i8');ids=np.asarray(ids,'i8')
    if x.shape!=(len(t),WIDTH) or np.any(np.diff(t)<=0) or np.any(ids<0) or np.any(ids>=len(t)):raise ValueError('sequence domain')
    start=np.maximum.accumulate(np.where(np.r_[True,np.diff(t)>GAP],np.arange(len(t)),0)); idx=ids[:,None]-np.arange(LOOKBACK-1,-1,-1); k=idx>=start[ids,None];j=np.maximum(idx,0);v=np.zeros((len(ids),LOOKBACK,WIDTH+2),'f4');v[:,:,:WIDTH]=x[j];v[:,:,WIDTH]=np.log1p((t[ids,None]-t[j])/1000);v[:,:,WIDTH+1]=k;v[~k]=0
    return v,k


def make_model():
    import torch
    from torch import nn
    class LN02(nn.Module):
        def __init__(self):
            super().__init__();self.encoder=nn.Sequential(nn.Linear(WIDTH+2,64),nn.LayerNorm(64),nn.SiLU());self.memory=nn.GRUCell(64,64);self.posterior=nn.Linear(64,LATENT);self.transition=nn.Linear(64,LATENT);self.latent=nn.Parameter(torch.empty(LATENT,24));nn.init.xavier_uniform_(self.latent)
            self.seed=nn.Linear(88,64);self.time=nn.Embedding(len(H),12);self.roll=nn.GRUCell(12+MARKS,64);self.mark=nn.Linear(64,MARKS);self.hazard=nn.Linear(64,3);self.query=nn.Linear(64,24);self.mark_embed=nn.Sequential(nn.Linear(MARKS,32),nn.SiLU(),nn.Linear(32,24))
        def forward(self,v,k):
            h=v.new_zeros((len(v),64));prior=h
            for i in range(v.shape[1]):
                if i==v.shape[1]-1:prior=h
                new=self.memory(self.encoder(v[:,i]),h);h=torch.where(k[:,i,None],new,h)
            logq=self.posterior(h).log_softmax(1);logp=self.transition(prior).log_softmax(1);z=logq.exp()@self.latent;state=torch.tanh(self.seed(torch.cat((h,z),1)));mark=v.new_zeros((len(v),MARKS));haz=[];marks=[];emb=[]
            for i in range(len(H)):
                clock=self.time.weight[i].expand(len(v),-1);state=self.roll(torch.cat((clock,mark),1),state);mark=self.mark(state);marks.append(mark);haz.append(self.hazard(state));emb.append(self.query(state))
            return dict(hazard=torch.stack(haz,1),marks=torch.stack(marks,1),embedding=torch.stack(emb,1),logq=logq,logp=logp)
    return LN02()


def objective(model,out,y,marks,known):
    import torch
    import torch.nn.functional as F
    # Competing-risk likelihood; stay, same-side renewal or opposite-side mark.
    eligible=y>=0
    if not eligible.any():raise ValueError('no mature renewal samples')
    renewal=F.cross_entropy(out['hazard'][eligible],y[eligible])
    if not known.any():raise ValueError('no observed rollout marks')
    rollout=F.smooth_l1_loss(out['marks'][known],marks[known])
    # Other eligible rows are contrastive negatives; no future targets are inputs.
    p=F.normalize(out['embedding'][known],dim=-1);q=F.normalize(model.mark_embed(marks[known]),dim=-1);N=min(len(p),512);p=p[:N];q=q[:N];scores=p@q.T/.15;contrast=(F.cross_entropy(scores,torch.arange(N,device=scores.device))+F.cross_entropy(scores.T,torch.arange(N,device=scores.device)))/2
    latent=(out['logq'].exp()*(out['logq']-out['logp'])).sum(1).mean()
    return renewal+rollout+.2*contrast+.05*latent


def fit_bank(months,lane,destination,*,training_authorized=False):
    if training_authorized is not True:raise PermissionError('LN02_R1 training not authorized')
    import torch
    months=list(months);plan=fit_plan(months,lane);b,s=lane[2:];dest=Path(destination)
    if dest.exists():raise FileExistsError(dest)
    if sum(c['own'] for c in plan['counts'])==0 or sum(c['opposite'] for c in plan['counts'])==0:raise ValueError('missing event class support')
    torch.manual_seed(20261126);model=make_model();opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.01);rng=np.random.default_rng(20261126)
    # Isolated new R1 fit; never invoked by ordinary driver. Inputs are causal.
    for epoch in range(8):
        for g,a,p in months:
            x=g.arrays['geometry'];t=a['decision_ms'];y=a[f'book{b}_hazard'][:,s];ids=rng.permutation(np.flatnonzero((y>=0).any(1)&a['market_known'].any(1)))
            for i in range(0,len(ids),256):
                j=ids[i:i+256];v,k=context(x,t,j);out=model(torch.from_numpy(v),torch.from_numpy(k));loss=objective(model,out,torch.from_numpy(y[j].astype('i8')),torch.from_numpy(a['market_marks'][j]),torch.from_numpy(a['market_known'][j]));opt.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),5);opt.step()
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='ln02_bank_') as td:
        tmp=Path(td)/'bank';tmp.mkdir();torch.save(model.state_dict(),tmp/'model.pt');(tmp/'metadata.json').write_text(json.dumps(dict(schema='LN02_R1',lane=lane,fit_through_ms=months[-1][2]['frontier_ms'],original_equivalence=False,authority_changed=False)));tmp.rename(dest)
    return dest


class Scorer:
    """New R1 learned consumer: independent receiver/teacher state, no order authority."""
    def __init__(self,path,lane):
        import torch
        path=Path(path);self.meta=json.loads((path/'metadata.json').read_text())
        if self.meta['schema']!='LN02_R1' or tuple(self.meta['lane'])!=lane or self.meta['authority_changed']:raise ValueError('bank identity')
        self.model=make_model();self.model.load_state_dict(torch.load(path/'model.pt',map_location='cpu',weights_only=True));self.model.eval();self.x=np.empty((0,WIDTH),'f4');self.t=np.empty(0,'i8')
    def score(self,x,t):
        import torch
        x=np.asarray(x,'f4');t=np.asarray(t,'i8')
        if not len(t) or np.any(t<=self.meta['fit_through_ms']) or (len(self.t) and t[0]<=self.t[-1]):raise ValueError('score chronology')
        old=len(self.t);x=np.r_[self.x,x];t=np.r_[self.t,t];results=[]
        with torch.no_grad():
            for i in range(old,len(t),2048):
                v,k=context(x,t,np.arange(i,min(i+2048,len(t))));o=self.model(torch.from_numpy(v),torch.from_numpy(k));p=o['hazard'].softmax(-1);surv=torch.cat([torch.ones((len(p),1)),p[:,:-1,0].cumprod(1)],1);inc=surv[:,:,None]*p[:,:,1:];results.append(dict(renewal_incidence=inc.numpy(),prospective_direction=inc.sum(1).numpy(),rollout=o['marks'].numpy(),latent=o['logq'].exp().numpy()))
        self.x=x[-LOOKBACK+1:].copy();self.t=t[-LOOKBACK+1:].copy();return {k:np.concatenate([r[k] for r in results]) for k in results[0]}
