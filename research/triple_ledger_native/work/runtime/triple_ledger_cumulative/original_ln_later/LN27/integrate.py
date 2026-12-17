"""Cycle 3: conditional admission on predicted novelty and parent reliability. No future parent or ledger reads in decoder."""
from selective import *
def arrays2(m,blend,calonly=False):
 b=np.memmap(W/f'selective{m:02}.bin',dtype=SCT,mode='r');t=b['t'].copy();f=b['fill'].copy();p=b['p'].copy();orig=b['orig'].copy();mask=b['mask'].copy();ps=b['parent'].copy();pdside=b['pside'].astype('i1');a,leg=target(m)
 # joint vs explicit missed-parent prediction; generic all-nine factorization retains independent information.
 wnov,wfactor=blend;v=(1-wnov-wfactor)*p[:,:2]+wnov*p[:,2:]+wfactor*orig[:,2:4];score=v.max(1);d=np.where(v[:,0]>=v[:,1],1,-1).astype('i1');allow=(mask&3)>0;score[~allow]=0;d[~allow]=0;role=orig[:,4];
 if calonly:
  z=calblock(t)&calblock(f);t,f,score,d,role,ps,pdside=[x[z] for x in [t,f,score,d,role,ps,pdside]];z=calblock(a[:,2]);a=a[z];leg=leg[z]
 return t,f,score,d,role,ps,pdside,a,leg

def search2():
 parent_caps=[];parent_hits=[];vol=[]
 for m in range(5,10):
  d=pd.read_csv(PAR/f'full_best_{m:02}.csv.gz');a,leg=target(m);z=calblock(d.decision_time_msc.to_numpy('i8'))&calblock(d.fill_time_msc.to_numpy('i8'));ref=a[calblock(a[:,2])];h,_=match(d.fill_time_msc.to_numpy('i8')[z],d.side.to_numpy('i1')[z],ref);parent_caps.append(int(z.sum()));parent_hits.append(int(h.sum()));vol.append(len(ref))
 (R/'cal_parent.json').write_text(json.dumps(dict(proposals=parent_caps,correct=parent_hits,ledger=vol),indent=2));rows=[]
 for blend in [(0.,0.),(.4,0.),(.8,0.),(.3,.3),(0.,.6),(.6,.2)]:
  arrs=[arrays2(m,blend,True) for m in range(5,10)];sample=np.concatenate([a[2][a[2]>0][::3] for a in arrs]);qs=np.unique(np.quantile(sample,[.45,.55,.65,.72,.78,.83,.87,.90,.92,.94,.955,.97,.98,.99]));
  for ratio in [.65,.85,1.,1.2,1.5,1.8,2.3]:
   for cd,rearm,conflict in [(1500,0.,0),(1000,0.,0),(1500,.35,0),(1500,.6,2500),(2500,.35,0)]:
    for thr in qs:
     cfg=dict(threshold=float(thr),ratio=ratio,cd=cd,rearm=rearm,conflict=conflict);ns=[];hits=[];ncs=[];late=[];sub=[]
     for a in arrs:
      ix,ds,ch,h,mp=grade(a,cfg);ns.append(len(ix));hits.append(int(h.sum()));ncs.append(int((ch==0).sum()));late.append(int((h&(a[7][:,2]%60000>=30000)&(a[7][:,2]%60000<45000)).sum()));sub.append(int((h&(a[8]>1)).sum()))
     n=sum(ns);h=sum(hits);vr=np.array(ns)/vol;row=dict(**cfg,novel=blend[0],factor=blend[1],proposals=n,correct=h,precision=h/max(n,1),min_volume=vr.min(),max_volume=vr.max(),volume=n/sum(vol),new_proposals=sum(ncs),late=sum(late),subsequent=sum(sub),worst_delta=min(np.array(hits)-parent_hits),counts=';'.join(map(str,ns)),hits=';'.join(map(str,hits)));row['safe']=bool(n<=sum(parent_caps) and vr.min()>=.95 and vr.max()<=1.15);rows.append(row)
  print('cycle3 calibration',blend,'best strict',max((r['correct'] for r in rows if r['safe']),default=0),'parent',sum(parent_hits),flush=True)
 d=pd.DataFrame(rows);d.to_csv(R/'integration_calibration.csv',index=False);s=d[d.safe];assert len(s)>0
 best=s.sort_values(['correct','precision'],ascending=False).iloc[0];rob=s.sort_values(['worst_delta','correct','precision'],ascending=False).iloc[0];late=s[s.correct>=max(sum(parent_hits)*.98,best.correct*.97)];balanced=late.sort_values(['subsequent','correct'],ascending=False).iloc[0] if len(late) else best
 def cfg(r):return {k:(int(r[k]) if k in ('cd','conflict') else float(r[k])) for k in ['threshold','ratio','cd','rearm','conflict','novel','factor']}
 sel={'LN27_best':cfg(best),'LN27_robust':cfg(rob),'LN27_balanced':cfg(balanced)};(R/'integration_selected.json').write_text(json.dumps(sel,indent=2));print('selected',sel,flush=True);return sel

def evaluate2(sel):
 rows=[];ph=[];qa=[]
 for name,g in sel.items():
  for m in range(5,10):
   a=arrays2(m,(g['novel'],g['factor']));t,f,v,d,r,ps,pds,ref,leg=a;ix,ds,ch,h,mp=grade(a,g);b=pd.read_csv(PAR/f'full_best_{m:02}.csv.gz');bh,_=match(b.fill_time_msc.to_numpy('i8'),b.side.to_numpy('i1'),ref);old=pd.read_csv(C/'results'/f'target_matches_{m:02}.csv.gz');assert np.array_equal(old.target_id,ref[:,0]);union=old[['LN04_R1','LN12_R1','LN16','LN19','LN21','LN25']].to_numpy(bool).any(1)
   n=len(ix);n0=int(h.sum());row=dict(name=name,month=m,ledger=len(ref),proposals=n,correct=n0,recall=n0/len(ref),precision=n0/max(n,1),volume=n/len(ref),first=int((h&(leg==1)).sum()),subsequent=int((h&(leg>1)).sum()),late=int((h&(ref[:,2]%60000>=30000)&(ref[:,2]%60000<45000)).sum()),new_channel_proposals=int((ch==0).sum()),new_channel_correct=int(((ch==0)&(mp>=0)).sum()),parent_proposals=len(b),parent_correct=int(bh.sum()),new=int((h&~bh).sum()),lost=int((bh&~h).sum()),outside_six_union=int((h&~union).sum()));rows.append(row)
   for lo,hi in [(0,5),(5,10),(10,20),(20,30),(30,45),(45,60)]:
    z=(ref[:,2]%60000>=lo*1000)&(ref[:,2]%60000<hi*1000);ph.append(dict(name=name,month=m,phase=f'{lo}-{hi-1}',ledger=int(z.sum()),correct=int((h&z).sum()),proposals=int(((t[ix]%60000>=lo*1000)&(t[ix]%60000<hi*1000)).sum())))
   k=min(30000,len(t));px,sd,cc=admit(t[:k],v[:k],d[:k],r[:k],ps[:k],pds[:k],g['threshold'],g['ratio'],g['cd'],g['rearm'],g['conflict']);assert np.array_equal(px,ix[ix<k]) and np.array_equal(sd,ds[ix<k]) and np.array_equal(cc,ch[ix<k]);qa.append(dict(name=name,month=m,events=k,admissions=len(px)))
   pd.DataFrame(dict(decision_time_msc=t[ix],fill_time_msc=f[ix],side=ds,channel=ch,target_id=np.where(mp>=0,ref[np.maximum(mp,0),0],-1))).to_csv(R/f'{name}_{m:02}.csv.gz',index=False);print('eval',row,flush=True)
 d=pd.DataFrame(rows);d.to_csv(R/'integration_monthly.csv',index=False);pd.DataFrame(ph).to_csv(R/'integration_phase.csv',index=False);(R/'integration_prefix.json').write_text(json.dumps(qa,indent=2));s=d[d.month>=6].groupby('name').agg(proposals=('proposals','sum'),correct=('correct','sum'),ledger=('ledger','sum'),first=('first','sum'),subsequent=('subsequent','sum'),late=('late','sum'),new=('new','sum'),lost=('lost','sum'),outside_six_union=('outside_six_union','sum'),new_channel_correct=('new_channel_correct','sum'),new_channel_proposals=('new_channel_proposals','sum'),min_volume=('volume','min'),max_volume=('volume','max'));s['recall']=s.correct/s.ledger;s['precision']=s.correct/s.proposals;s.to_csv(R/'integration_summary.csv');print(s.to_string(),flush=True)
if __name__=='__main__':evaluate2(search2())
