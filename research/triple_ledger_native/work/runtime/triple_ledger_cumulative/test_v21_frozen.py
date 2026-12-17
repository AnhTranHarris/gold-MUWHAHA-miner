"""Frozen-model source fixtures, historical calibration reconstruction, controlled received WAIT."""
import numpy as np,json
from v21_source import *
from verify_v19 import route_all
from v20_source import OriginalV20

def select(stats,thresholds):
 best=(0,0);t=np.inf
 for k,(dn,dw,dc,da) in enumerate(stats):
  if dn>=0 and dw>=0 and dc>=0 and da>=0 and (dw,dc)>best:best=(dw,dc);t=float(thresholds[k])
 return t

def expected(ref,m,par,old,basis,state,waitstate,eligible):
 n=len(par);p,sc=ref.distribution(m,basis);tab=ref.tab[m];z=np.stack([tab[0],tab[1],tab.mean(0)]);a=np.stack([ref.rr['scores'](t)[state] for t in z],axis=1);w=ref.rr['scores'](z[2])[waitstate].argmax(1);off=np.full((3,n,38),-1,'i4');gates=np.zeros((n,2),'f4');d=ref.correct
 for mode in range(2):
  parent=par[:,mode];hit=parent>=0;c=ref.c[m,mode];rc=ref.rc[m,mode];o=off[0,:,19*mode:19*(mode+1)];o[:,0]=parent;o[:,1]=old[:,mode];o[:,11]=parent
  for j,name in enumerate(MAIN[2:6]):o[:,2+j]=d(parent.copy(),sc[:,j],c.loc[name].to_numpy())
  o[:,6]=np.where((parent==1)&(o[:,4]==0),0,parent);o[:,7]=np.where((parent==0)&(o[:,4]==1),1,parent);o[:,8]=np.where((o[:,3]==o[:,4])&(o[:,4]!=parent),o[:,4],parent);o[:,9]=np.where(hit,sc[:,3].argmax(1),-1) if m>=2 else parent
  o[:,10]=np.where(~hit&eligible&(sc[:,3].max(1)>c.loc['R141_full_compete','buy']),sc[:,3].argmax(1),parent)
  for j,name in enumerate(RENEW[1:4]):o[:,12+j]=d(parent.copy(),a[:,j],rc.loc[name].to_numpy())
  o[:,15]=np.where(hit,a[:,2].argmax(1),-1) if m>=2 else parent;o[:,16]=np.where(~hit&eligible&(a[:,2].max(1)>rc.loc['R145_full_compete','buy']),a[:,2].argmax(1),parent)
  gm=ref.gm[m][mode];gates[:,mode]=gm[np.maximum(parent,0),state,0]+.25*gm[np.maximum(parent,0),state,1];wait=hit&(gates[:,mode]>rc.loc['R146_wait','buy']);o[:,17]=np.where(wait,-1,parent);off[1,wait,19*mode+17]=w[wait];o[:,18]=np.where(hit& (m>=2),-1,parent);off[1,hit&(m>=2),19*mode+18]=w[hit&(m>=2)]
 return p,sc,a,off,gates

def main():
 a=np.load(ROOT/'v21_fixture_capture.npz');par=a['parent'];old=a['r131'];du=a['duration'];reg=a['reg'];morph=a['morph'];state=a['state'];stage=a['stage'];d=stage['d'];el=stage['eligible'];q=np.fromfile(ROOT/'quotes.bin',dtype=[('t','i8'),('b','i4'),('a','i4')]);n=len(par);r=OriginalV21();X=r.r['xget']((du,reg,morph),slice(None));i=np.unique(np.r_[np.linspace(0,n-1,96).astype('i4'),np.flatnonzero((par>=0).any(1))[::max(1,np.count_nonzero((par>=0).any(1))//96)]]);rec=[];calchecks=0;gatechecks=0
 for m in range(1,10):
  if m>=2:
   with np.load(SRC/f'pred{m-1}.npz') as z:prev=dict(z)
   with np.load(SRC/f'renewal_pred{m-1}.npz') as z:rp=dict(z)
   hist=[]
   for k in range(max(2,m-2),m):
    with np.load(SRC/f'renewal_pred{k}.npz') as z:hist.append(dict(z))
   for mode in range(2):
    np.testing.assert_array_equal(r.gm[m][mode],r.rr['learn'](hist,mode));gatechecks+=r.gm[m][mode].size
    for j,name in enumerate(MAIN[2:6]):
     th=load(ROOT/'original_v20'/'research.py',{'correction'})['correction'](prev['p'][:,mode],prev['y'],prev['v'],prev['sc'][:,j]) if m>=3 else [np.inf]*2;np.testing.assert_allclose(r.c[m,mode].loc[name].to_numpy(),th,rtol=1e-7,atol=1e-8);calchecks+=2
    for j,name in enumerate(RENEW[1:4]):
     th=load(ROOT/'original_v20'/'research.py',{'correction'})['correction'](rp['p'][:,mode],rp['y'],rp['v'],rp['sc'][:,j]) if m>=3 else [np.inf]*2;np.testing.assert_allclose(r.rc[m,mode].loc[name].to_numpy(),th,rtol=1e-7,atol=1e-8);calchecks+=2
    np.testing.assert_allclose(r.c[m,mode].loc['R141_full_compete','buy'],select(prev['new_stats'][mode],prev['thresholds'][mode]) if m>=3 else np.inf,rtol=1e-7);calchecks+=1
    for j,name in enumerate(['R145_full_compete','R146_wait']):np.testing.assert_allclose(r.rc[m,mode].loc[name,'buy'],select(rp['stats'][mode,j],rp['thresholds'][mode,j]) if m>=3 else np.inf,rtol=1e-7);calchecks+=1
  # compare every archived renewal state lookup and each source distribution on all origins, then exact received callback on deterministic probe subset
  pred,sc,rs,off,gates=expected(r,m,par,old,X,state[d[0]],state[d[1]],el[0]>0);coords=0;offers=0
  for j in i:
   x,o,p=r.stage(m,int(j),0,int(state[d[0,j]]),int(el[0,j]),int(a['rows']['pop'][j]),par[j],old[j],du[j],reg[j],morph[j]);np.testing.assert_allclose(x[406:534],pred[j].ravel(),rtol=5e-5,atol=5e-6,equal_nan=True);np.testing.assert_allclose(x[534:542],sc[j].ravel(),rtol=5e-5,atol=5e-6);np.testing.assert_array_equal(x[584:590],rs[j].ravel());np.testing.assert_array_equal(o,off[0,j]);coords+=142;offers+=len(o)
   if (par[j]>=0).any():
    x,o,p=r.stage(m,int(j),1,int(state[d[1,j]]),int(el[1,j]),int(a['rows']['pop'][j]),par[j],np.full(2,-1),np.full(60,np.nan,'f4'),np.full(84,np.nan,'f4'),np.full(96,np.nan,'f4'));np.testing.assert_array_equal(o,off[1,j]);offers+=len(o)
  # original capacity router independent of actual authority
  routed=route_all(d,q['t'],el,off,np.ones_like(off,'f4'));rec.append(dict(month=m,distribution_coordinates=pred.size,callback_coordinates=coords,callback_offers=offers,renewal_table_coordinates=r.tab[m].size,admitted=int((routed>=0).sum()),wait_proposals=int((off[1,:,[17,36]]>=0).sum())));print('V21 fixture',rec[-1],flush=True)
 # forced non-default prior gate branches only in test object. No threshold change in saved policy.
 r.rc[4,0].loc['R146_wait','buy']=-np.inf;r.rc[4,1].loc['R146_wait','buy']=-np.inf
 hit=np.flatnonzero((par>=0).any(1))[:32];wait_count=0
 for j in hit:
  _,o,_=r.stage(4,int(j),0,int(state[d[0,j]]),1,0,par[j],old[j],du[j],reg[j],morph[j]);assert np.all(o[[17,36]]==-1);_,o,_=r.stage(4,int(j),1,int(state[d[1,j]]),1,0,par[j],[-1,-1],np.full(60,np.nan,'f4'),np.full(84,np.nan,'f4'),np.full(96,np.nan,'f4'));assert np.array_equal(o[[17,36]]>=0,par[j]>=0);wait_count+=int(np.count_nonzero(o[[17,36]]>=0))
 (ROOT/'v21_frozen_receipt.json').write_text(json.dumps(dict(status='PASS',months=rec,calibration_checks=calchecks,gate_model_coordinates=gatechecks,controlled_wait_proposals=wait_count,fit_called=False,scope='Archived bank fixtures, prior-month calibration arithmetic, no chronological later-month market replay'),indent=2)+'\n');print('controlled V21 wait',wait_count,flush=True)
if __name__=='__main__':main()
