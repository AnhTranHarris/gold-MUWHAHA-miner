"""Targeted follow-up: phase-conditioned admission, motivated by already-known late-phase bias.
May 1-15 frozen scorer, May 16-31 only threshold/cooldown allocation. Reused Jun-Sep diagnostic,
not a fresh holdout. A bounded DP chooses phase policy under whole-system volume; never runtime quotas.
"""
from router import *
BINS=np.array([0,5,10,20,30,45,60],dtype='i8')
@nb.njit(cache=True)
def pselect(t,score,threshold,cd):
 out=np.empty(len(t),np.int32);i=n=0;last=-10**18
 while i<len(t):
  j=i+1;best=i
  while j<len(t) and t[j]==t[i]:
   if score[j]>score[best]:best=j
   j+=1
  phase=t[i]//1000%60;k=0
  while k<5 and phase>=BINS[k+1]:k+=1
  if score[best]>=threshold[k] and t[i]-last>=cd[k]:out[n]=best;n+=1;last=t[i]
  i=j
 return out[:n]
def phase(t):return np.searchsorted(BINS[1:],t//1000%60,side='right')
def calibrate():
 r=prepare(5);a,_=target(5);cfg=json.loads((O/'router_selected.json').read_text());cut=cfg['split_cut_msc'];mask=r['t']>=cut;z={k:v[mask] for k,v in r.items()};ref=a[a[:,2]>=cut];s=score_models(z,load_models())['nonlinear_context'];p=phase(z['t']);tp=phase(ref[:,2]);options=[];rows=[]
 for k in range(6):
  ix=np.flatnonzero(p==k);local={q:v[ix] for q,v in z.items()};rr=ref[tp==k];score=s[ix];os=[]
  for h in np.unique(np.r_[np.quantile(score,np.linspace(0,.995,48)),np.nextafter(score.max(),np.inf)]):
   for cd in [0,250,500,1000,1500,2500]:
    ii=select(local['t'],score,float(h),cd);g=grade(local,rr,ii);v=dict(phase=k,threshold=float(h),cooldown=cd,**g);os.append(v);rows.append(v)
  options.append(os)
 # Determine protective late floor from best frozen single-model May calibration, not eval months.
 props=pd.read_csv(O/'proposals_05.csv.gz');late_ref=ref[tp==4];best_late=0
 for n in NAMES:
  q=props[(props.model==n)&(props.decision_time_msc>=cut)];q=q[phase(q.decision_time_msc.to_numpy('i8'))==4];g=grade({'fill':q.fill_time_msc.to_numpy(),'side':q.side.to_numpy()},late_ref,np.arange(len(q)));best_late=max(best_late,g['correct'])
 pd.DataFrame(rows).to_csv(O/'phase_calibration_options.csv',index=False);chosen={};maxcount=int(1.15*len(ref));mincount=int(np.ceil(.95*len(ref)));bin_size=25
 for kind in ['phase_allocated','phase_protected']:
  st={0:(0,0,[])} # approximate count bins: score, exact count, choices
  for k,os in enumerate(options):
   if kind=='phase_protected' and k==4:os=[x for x in os if x['correct']>=np.ceil(.8*best_late)]
   # prune by count bin: keep option with max local matches, lower proposals tie
   b={}
   for v in os:
    kk=v['proposals']//bin_size;old=b.get(kk)
    if old is None or (v['correct'],-v['proposals'])>(old['correct'],-old['proposals']):b[kk]=v
   nxt={}
   for cnt,(hits,n,prior) in st.items():
    for v in b.values():
     nn=n+v['proposals'];hh=hits+v['correct']
     if nn>maxcount+250:continue
     key=nn//bin_size;old=nxt.get(key)
     if old is None or (hh,-nn)>(old[0],-old[1]):nxt[key]=(hh,nn,prior+[v])
   st=nxt
  tested=[]
  # exact causal evaluation of the top DP allocations and nearby volume states; no per-phase quotas at inference.
  for h,n,v in sorted(st.values(),key=lambda a:a[0],reverse=True)[:180]:
   if n<mincount-100 or n>maxcount+250:continue
   hs=np.array([x['threshold'] for x in v]);cs=np.array([x['cooldown'] for x in v]);ii=pselect(z['t'],s,hs,cs);g=grade(z,ref,ii);hit,_=match_detail(z['fill'][ii],z['side'][ii],ref);g['late_correct']=int((hit&(tp==4)).sum());g['thresholds']=hs.tolist();g['cooldowns']=cs.tolist()
   if .95<=g['volume_ratio']<=1.15 and (kind!='phase_protected' or g['late_correct']>=np.ceil(.8*best_late)):tested.append(g)
  if tested:chosen[kind]=max(tested,key=lambda g:(g['correct'],g['precision']));print(kind,chosen[kind],flush=True)
  else:print('no calibration-safe',kind,flush=True)
 (O/'phase_challenger_selected.json').write_text(json.dumps({'cut_msc':cut,'bins':BINS.tolist(),'late_individual_best':best_late,'late_floor':int(np.ceil(.8*best_late)),'selected':chosen},indent=2));return chosen

def evaluate(chosen):
 models=load_models();rows=[];coh=[]
 for m in range(6,10):
  r=prepare(m);a,_=target(m);score=score_models(r,models)['nonlinear_context'];tp=phase(a[:,2]);
  for name,v in chosen.items():
   ix=pselect(r['t'],score,np.array(v['thresholds']),np.array(v['cooldowns']));g=grade(r,a,ix);hit,mp=match_detail(r['fill'][ix],r['side'][ix],a);rows.append(dict(name=name,month=m,**g));pd.DataFrame(dict(decision_time_msc=r['t'][ix],fill_time_msc=r['fill'][ix],side=r['side'][ix],target_id=np.where(mp>=0,a[np.maximum(mp,0),0],-1))).to_csv(O/f'{name}_{m:02}.csv.gz',index=False)
   for k in range(6):coh.append(dict(name=name,month=m,phase=k,ledger=int((tp==k).sum()),correct=int((hit&(tp==k)).sum())))
 d=pd.DataFrame(rows);d.to_csv(O/'phase_challenger_grades.csv',index=False);pd.DataFrame(coh).to_csv(O/'phase_challenger_cohorts.csv',index=False);print(d.to_string(index=False),flush=True)
 if len(d):
  g=d.groupby('name').agg(proposals=('proposals','sum'),correct=('correct','sum'),min_volume=('volume_ratio','min'),max_volume=('volume_ratio','max'));g['recall']=g.correct/109193;g['precision']=g.correct/g.proposals;g.to_csv(O/'phase_challenger_summary.csv');print(g.to_string(),flush=True)
if __name__=='__main__':evaluate(calibrate())
