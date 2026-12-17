"""AOVL30: fixed-fill, dual-direction retrospective quote oracle; NOT a trading policy."""
from __future__ import annotations
import argparse, hashlib, json, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from numba import njit

QT=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')])
H=30_000
FEE=2 # inherited illustrative round-trip cents per ounce at 0.01 lot
GAP=2_000 # inherited diagnostic, not a trade gate
PINS={
'R9_JAN_COINEXX_HYPOTHETICAL_OUTCOME_OVERLAY_V1_20261122.zip':'4681779bd3be25256c7331090ab366cae56e444e693defbe3cd7655b070f665b',
'R9_FEB_SEP_COINEXX_244372_OUTCOME_ALIGNED_MERGE_V1_20261122.zip':'335717b740c1ab8684f7d4f73e638f4cd5ca8485587e7107336ec9d462683837'}
COLS=['original_row','side','entry_time_msc','exit_time_msc','entry_bid_usd','entry_ask_usd','exit_bid_usd','exit_ask_usd','aligned_net_usd','hindsight_outcome_conditioned','causal_backtest_eligible']
FIELDS=['peak_cents','peak_ordinal','peak_age_ms','min_cents','pre_peak_min_cents','first_positive_age_ms','positive_ms','positive_quotes','positive_episodes','longest_positive_ms','end_mark_cents','max_giveback_cents']
CLOCKS=np.array([500,1000,5000,15000,30000,45000,180000,420000,900000,1800000,3600000,14400000],dtype=np.int64)
FEAT=['quote_count','span_ms','bid_delta','ask_delta','bid_up_sq','bid_down_sq','ask_up_sq','ask_down_sq','bid_range_position','ask_range_position','bid_efficiency','ask_efficiency','mean_spread','spread_delta','bid_up_events','bid_down_events','ask_up_events','ask_down_events','bid_ask_signed_area','bid_reversals','ask_reversals','bid_high_age_ms','bid_low_age_ms','ask_high_age_ms','ask_low_age_ms']

def digest(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def refs(root):
    data={}
    for name,expected in PINS.items():
        p=Path(root)/name
        if digest(p)!=expected: raise ValueError(f'archive hash mismatch: {name}')
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if not n.endswith('INDEPENDENT_OUTCOME_ORACLE_V1.csv'): continue
                d=pd.read_csv(z.open(n),usecols=COLS)
                m=int(pd.to_datetime(d.entry_time_msc.iloc[len(d)//2],unit='ms').month)
                if m in data: raise ValueError('duplicate reference month')
                if not d.side.isin(['BUY','SELL']).all(): raise ValueError('unknown side')
                if not ((d.hindsight_outcome_conditioned==1)&(d.causal_backtest_eligible==0)).all(): raise ValueError('reference flags changed')
                for col in ['entry_bid','entry_ask','exit_bid','exit_ask','aligned_net']:
                    d[col+'_cents']=np.rint(d[col+'_usd']*100).astype('int64')
                d['reference_hold_ms']=d.exit_time_msc-d.entry_time_msc
                pnl=np.where(d.side=='BUY',d.exit_bid_cents-d.entry_ask_cents,d.entry_bid_cents-d.exit_ask_cents)-FEE
                if not np.array_equal(pnl,d.aligned_net_cents): raise ValueError('reference economic mismatch')
                data[m]=d
    d=pd.concat(data.values())
    if len(d)!=272352 or d.original_row.nunique()!=272352 or d.aligned_net_cents.sum()!=36069305 or set(data)!=set(range(1,10)):
        raise ValueError('reference population mismatch')
    return data

@njit
def locate(t,b,a,tt,bb,aa,minimum):
    start=max(np.searchsorted(t,tt),minimum); j=start; first=-1; count=0
    while j<len(t) and t[j]==tt:
        if b[j]==bb and a[j]==aa:
            if first<0: first=j
            count+=1
        j+=1
    return first,count

@njit
def align(t,b,a,ft,fb,fa,et,eb,ea):
    result=np.full((len(ft),4),-1,np.int64)
    for i in range(len(ft)):
        f,c=locate(t,b,a,ft[i],fb[i],fa[i],0)
        e,ec=locate(t,b,a,et[i],eb[i],ea[i],f+1) if f>=0 else (-1,0)
        result[i,0]=f;result[i,1]=e;result[i,2]=c;result[i,3]=ec
    return result

@njit
def oracle(t,b,a,f,fee=FEE):
    """Earliest ordinal wins a tied peak; both positive and nonpositive retained.
    Coverage: first quote at/after deadline, max adjacent gap through that quote.
    Marks after deadline never eligible. Quote-state dwell assumes last mark persists.
    """
    result=np.full((2,12),np.nan,np.float64)
    if f<0 or f>=len(t): return result,0,0,0,0,-1
    deadline=t[f]+H
    stop=np.searchsorted(t,deadline,side='right'); witness=np.searchsorted(t,deadline,side='left')
    complete=witness<len(t); end=min(witness,len(t)-1) if complete else len(t)-1
    # Only consider adjacent gaps relevant to the horizon.
    maxgap=0
    for j in range(f+1,end+1): maxgap=max(maxgap,t[j]-t[j-1])
    if stop<=f+1: return result,0,int(complete),maxgap,0,witness if complete else -1
    for k in range(2):
        high=-1e18;low=1e18;prelow=0.; first=-1;positive=0;posq=0;episodes=0;longest=0;run=0;was=False;giveback=0.;worst_before=0.;peakord=-1;mark=0.
        # Entry-side executable close mark is negative spread + fee; no same-ordinal exit allowed.
        worst_before=float(b[f]-a[f]-fee)
        for j in range(f+1,stop):
            mark=float(b[j]-a[f]-fee if k==0 else b[f]-a[j]-fee)
            worst_before=min(worst_before,mark)
            low=min(low,mark)
            if mark>high:
                high=mark;peakord=j;prelow=worst_before
            giveback=max(giveback,high-mark)
            dwell=max(0,min(deadline,t[j+1] if j+1<len(t) else t[j])-t[j])
            if mark>0:
                if first<0:first=t[j]-t[f]
                if not was:episodes+=1;run=0
                positive+=dwell;posq+=1;run+=dwell;longest=max(longest,run);was=True
            else:was=False;run=0
        result[k,0]=high;result[k,1]=peakord;result[k,2]=t[peakord]-t[f];result[k,3]=low;result[k,4]=prelow;result[k,5]=first;result[k,6]=positive;result[k,7]=posq;result[k,8]=episodes;result[k,9]=longest;result[k,10]=mark;result[k,11]=giveback
    return result,stop-f-1,int(complete),maxgap,int(complete and maxgap<=GAP),witness if complete else -1

@njit
def paired(t,b,a,anchors):
    out=np.empty((len(anchors),2,12),np.float64);meta=np.empty((len(anchors),5),np.int64)
    for i in range(len(anchors)):
        r,n,complete,gap,strict,w=oracle(t,b,a,anchors[i]);out[i]=r;meta[i,0]=n;meta[i,1]=complete;meta[i,2]=gap;meta[i,3]=strict;meta[i,4]=w
    return out,meta

@njit
def history(t,b,a,d,windows):
    """Feature snapshot ends at decision ordinal d, NEVER at future fill ordinal."""
    out=np.full((len(windows),25),np.nan,np.float64)
    if d<0:return out
    # One reverse sweep for extrema and squared increments; calculate each horizon separately.
    for k in range(len(windows)):
        l=np.searchsorted(t,t[d]-windows[k]);n=d-l+1
        if n<1:continue
        lb=b[l];hb=b[l];la=a[l];ha=a[l];ilb=l;ihb=l;ila=l;iha=l
        bp=0.;bn=0.;ap=0.;an=0.;bv=0.;av=0.;sp=0.;bu=0;bd=0;au=0;ad=0;area=0.;br=0;ar=0;bs=0;ass=0
        for j in range(l,d+1):
            sp+=a[j]-b[j]
            if b[j]<=lb:lb=b[j];ilb=j
            if b[j]>=hb:hb=b[j];ihb=j
            if a[j]<=la:la=a[j];ila=j
            if a[j]>=ha:ha=a[j];iha=j
            if j==l:continue
            x=float(b[j]-b[j-1]);y=float(a[j]-a[j-1]);bv+=abs(x);av+=abs(y)
            area+=float(b[j-1]-b[l])*y-float(a[j-1]-a[l])*x
            if x>0:bp+=x*x;bu+=1
            if x<0:bn+=x*x;bd+=1
            if y>0:ap+=y*y;au+=1
            if y<0:an+=y*y;ad+=1
            sx=1 if x>0 else (-1 if x<0 else 0);sy=1 if y>0 else (-1 if y<0 else 0)
            if sx:
                if bs and bs!=sx:br+=1
                bs=sx
            if sy:
                if ass and ass!=sy:ar+=1
                ass=sy
        out[k,0]=n;out[k,1]=t[d]-t[l];out[k,2]=b[d]-b[l];out[k,3]=a[d]-a[l];out[k,4]=bp;out[k,5]=bn;out[k,6]=ap;out[k,7]=an
        out[k,8]=(b[d]-lb)/max(1,hb-lb);out[k,9]=(a[d]-la)/max(1,ha-la);out[k,10]=(b[d]-b[l])/max(1.,bv);out[k,11]=(a[d]-a[l])/max(1.,av);out[k,12]=sp/n;out[k,13]=(a[d]-b[d])-(a[l]-b[l]);out[k,14]=bu;out[k,15]=bd;out[k,16]=au;out[k,17]=ad;out[k,18]=area/2;out[k,19]=br;out[k,20]=ar;out[k,21]=t[d]-t[ihb];out[k,22]=t[d]-t[ilb];out[k,23]=t[d]-t[iha];out[k,24]=t[d]-t[ila]
    return out

@njit
def batch_history(t,b,a,anchors,windows):
    result=np.empty((len(anchors),len(windows),25),np.float32)
    for i in range(len(anchors)):result[i]=history(t,b,a,anchors[i]-1,windows)
    return result

def classify(b,s):
    if not np.isfinite(b) or not np.isfinite(s):return 'UNKNOWN'
    if b>0 and s<=0:return 'BUY_ONLY'
    if s>0 and b<=0:return 'SELL_ONLY'
    if b>0 and s>0:return 'BOTH_PROFIT'
    if max(b,s)==0:return 'BREAKEVEN_AVAILABLE'
    return 'NEITHER_PROFIT'

def ledger(d,month,al,out,meta):
    x=pd.DataFrame({'reference_id':d.original_row,'month':month,'reference_side':d.side,'reference_net_cents':d.aligned_net_cents,'reference_hold_ms':d.reference_hold_ms,'entry_time_msc':d.entry_time_msc,'exit_time_msc':d.exit_time_msc,'fill_ordinal':al[:,0],'reference_exit_ordinal':al[:,1],'entry_match_count':al[:,2],'exit_match_count':al[:,3],'quote_count':meta[:,0],'horizon_observed':meta[:,1],'max_gap_ms':meta[:,2],'strict_continuity':meta[:,3],'maturity_ordinal':meta[:,4]})
    for k,s in enumerate(['buy','sell']):
        for j,c in enumerate(FIELDS): x[s+'_'+c]=out[:,k,j]
    b=x.buy_peak_cents.to_numpy();s=x.sell_peak_cents.to_numpy();buy=x.reference_side=='BUY';valid=np.isfinite(b)&np.isfinite(s)&(x.horizon_observed==1)&(x.reference_exit_ordinal>=0)
    x['observed_opportunity_class']=[classify(u,v) for u,v in zip(b,s)]
    x['opportunity_class']=np.where(valid,x.observed_opportunity_class,'UNKNOWN')
    x['best_direction']=np.where(valid,np.where(b>s,'BUY',np.where(s>b,'SELL','TIE')),'UNKNOWN')
    x['best_trade_cents']=np.where(valid,np.maximum(b,s),np.nan)
    x['best_action_cents']=np.where(valid,np.maximum(0,np.maximum(b,s)),np.nan)
    x['same_side_peak_cents']=np.where(valid,np.where(buy,b,s),np.nan)
    x['opposite_side_peak_cents']=np.where(valid,np.where(buy,s,b),np.nan)
    x['direction_regret_cents']=x.best_trade_cents-x.same_side_peak_cents
    comp=valid&(x.reference_hold_ms<=H)&(x.reference_hold_ms>=0)
    x['reference_exit_comparable']=comp.astype(int)
    x['exit_regret_cents']=np.where(comp,x.same_side_peak_cents-x.reference_net_cents,np.nan)
    x['total_trade_regret_cents']=np.where(comp,x.best_trade_cents-x.reference_net_cents,np.nan)
    x['wait_inclusive_regret_cents']=np.where(comp,x.best_action_cents-x.reference_net_cents,np.nan)
    x['direction_correct_exclusive']=np.where(x.opportunity_class.isin(['BUY_ONLY','SELL_ONLY']),((buy&(x.opportunity_class=='BUY_ONLY'))|(~buy&(x.opportunity_class=='SELL_ONLY'))).astype(float),np.nan)
    x['hindsight_outcome_conditioned']=1;x['causal_backtest_eligible']=0
    # Reference exit can never beat the same-side optimum at a matched in-horizon anchor.
    if (x.loc[comp,'exit_regret_cents']<0).any():raise ValueError('same side peak below matched exit')
    if not np.allclose(x.loc[comp,'total_trade_regret_cents'],x.loc[comp,'direction_regret_cents']+x.loc[comp,'exit_regret_cents']):raise ValueError('regret identity failed')
    return x

def loadq(p,meta):
    if digest(p)!=meta['sha256'] or p.stat().st_size!=meta['rows']*QT.itemsize:raise ValueError(f'quote pin mismatch: {p}')
    q=np.memmap(p,QT,'r');return q

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--references',type=Path,required=True);ap.add_argument('--quotes',type=Path);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--features',action='store_true',help='Optional CPU-intensive causal descriptors; excludes future labels');ap.add_argument('--audit-only',action='store_true');args=ap.parse_args();args.out.mkdir(parents=True,exist_ok=False)
    ds=refs(args.references)
    receipt=[]
    for m,d in sorted(ds.items()):
        short=d.reference_hold_ms<=H
        receipt.append({'month':m,'rows':len(d),'net_cents':int(d.aligned_net_cents.sum()),'within_30s':int(short.sum()),'within_30s_net_cents':int(d.loc[short,'aligned_net_cents'].sum()),'buy':int((d.side=='BUY').sum()),'sell':int((d.side=='SELL').sum())})
    pd.DataFrame(receipt).to_csv(args.out/'source_audit.csv',index=False)
    if args.audit_only:return
    if args.quotes is None:raise ValueError('--quotes required for paired oracle')
    pins=json.loads(Path(__file__).with_name('quote_pins.json').read_text());summ=[]
    # Verify all required month caches before producing any labels.
    for m in range(1,10):loadq(args.quotes/f'month{m:02}.bin',pins[str(m)])
    for m,d in sorted(ds.items()):
        q=np.memmap(args.quotes/f'month{m:02}.bin',QT,'r');n0=len(q)
        # Include only adjacent prefix needed by boundary paths; never duplicate the full corpus.
        if m<9:
            nxt=np.memmap(args.quotes/f'month{m+1:02}.bin',QT,'r')
            if nxt['t'][0]<q['t'][-1]:raise ValueError('month chronology overlap')
            end=np.searchsorted(nxt['t'],q['t'][-1]+H,side='left');end=min(len(nxt),end+1)
            if end and nxt['t'][0]<=q['t'][-1]+H:q=np.concatenate((q,nxt[:end]))
        t,b,a=q['t'],q['b'],q['a'];vals=[d[c].to_numpy('int64') for c in ['entry_time_msc','entry_bid_cents','entry_ask_cents','exit_time_msc','exit_bid_cents','exit_ask_cents']];al=align(t,b,a,*vals)
        if np.any(al[:,0]>=n0):raise ValueError('reference fill outside its pinned month')
        if np.any(al[:,:2]<0):raise ValueError(f'quote alignment failed in month {m}')
        out,meta=paired(t,b,a,al[:,0]);x=ledger(d,m,al,out,meta);x.to_csv(args.out/f'oracle_{m:02}.csv.gz',index=False)
        for scope,sub in [('all_observed',x),('strict',x[x.strict_continuity==1])]:
            for (side,c),g in sub.groupby(['reference_side','opportunity_class']):summ.append({'month':m,'scope':scope,'reference_side':side,'class':c,'n':len(g),'decisive_correct':g.direction_correct_exclusive.sum(min_count=1),'direction_regret_cents':g.direction_regret_cents.sum(min_count=1),'exit_regret_cents':g.exit_regret_cents.sum(min_count=1),'comparable_exit_rows':int(g.reference_exit_comparable.sum()),'best_trade_cents':g.best_trade_cents.sum(min_count=1),'reference_net_cents':int(g.reference_net_cents.sum())})
        if args.features:
            # Separate artifact, no source outcome, future fill price or future timestamp inputs.
            # Missing pre-month context is visible in span_ms; no invented lookback history.
            for j in range(0,len(d),2048):
                sl=slice(j,j+2048);f=al[sl,0];h=batch_history(t,b,a,f,CLOCKS).reshape(len(f),-1);v=pd.DataFrame(h,columns=[f'{int(w)}ms_{k}' for w in CLOCKS for k in FEAT]);v.insert(0,'decision_ordinal',f-1);v.insert(0,'reference_id',d.original_row.iloc[sl].to_numpy());v.to_csv(args.out/f'causal_{m:02}.csv.gz',mode='wt' if j==0 else 'at',header=j==0,index=False,compression='gzip')
        print('month',m,'rows',len(x),'strict',int(x.strict_continuity.sum()),flush=True)
    pd.DataFrame(summ).to_csv(args.out/'direction_matrix.csv',index=False)

if __name__=='__main__':main()
