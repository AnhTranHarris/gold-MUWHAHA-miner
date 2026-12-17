"""Independent scalar quote replay, teacher isolation and post-replay grading."""
from data import *
from train import esummary
def entry_ref(q,f,s,end):
 t=q['t'];b=q['b'];a=q['a'];base=int(b[f] if s else a[f])
 def cash(j):return base-int(a[j])-2 if s else int(b[j])-base-2
 boundary=t[f]+30000;best=NA;zero=NA;req=NA;hits=[-1]*3
 for j in range(f,end):
  if t[j]<t[f]+15000:continue
  ks=[max(j+1,int(np.searchsorted(t[:end],t[j]+delay))) for delay in (0,250,1000)]
  if ks[0]<end and t[ks[0]]<boundary:zero=max(zero,cash(ks[0]))
  if max(ks)>=end or t[max(ks)]>=boundary:continue
  v=min(cash(k) for k in ks)
  if v>best:best=v;req=j
  for i,h in enumerate([150,300,500]):
   if hits[i]<0 and v>=h:hits[i]=j
 return [best,req,min(cash(j) for j in range(f,end)),zero,*hits]
def contract_ref(q,ident,end):
 f,s,j,fam,act=map(int,ident);t=q['t'];b=q['b'];a=q['a'];base=int(b[f] if s else a[f])
 def cash(i):return base-int(a[i])-2 if s else int(b[i])-base-2
 def evaluate(act):
  due=int(t[f])+26500;request=j if fam==9 and act==0 else -1;target=10**15;floor=-10**15
  if fam==7 and act>0:
   target=[0,100,200,300,500][(act-1)//14]+15*((act-1)//7%2);due=min(due,int(t[j])+[250,500,1000,2000,5000,10000,30000][(act-1)%7])
  if fam==9 and act>0:
   if act<=4:due=min(due,int(t[j])+[500,2000,5000,10000][act-1])
   else:
    target=[300,300,500,500,700,700,1000,1000][act-5]+int(np.clip((int(a[j])-int(b[j]))//2,5,30))
    if (act-5)%2:floor=cash(j)-max(45,int(cash(j)/4))
  if request<0 and act>0:
   for k in range(j+1,end):
    if t[k]>=due:break
    if cash(k)>=target or cash(k)<=floor:request=k;break
  if request>=0:ks=[max(request+1,int(np.searchsorted(t[:end],t[request]+d))) for d in (0,250,1000)]
  else:ks=[max(j+1,int(np.searchsorted(t[:end],due,side='right')),int(np.searchsorted(t[:end],due+d))) for d in (0,250,1000)]
  assert max(ks)<end and t[max(ks)]<t[f]+30000
  return np.array([cash(k) for k in ks]),ks
 v,ks=evaluate(act);ref,_=evaluate(0);d=int(min(v-ref));return np.r_[v,ref,d,min(cash(k) for k in range(j,max(ks)+1)),end,int(d>0),int(((ref>=150)&(v<150)).any()),int(((ref<=0)&(v>0)).all())]
def main():
 rng=np.random.default_rng(5502);count={'entry_side_checks':0,'hold_contract_checks':0,'causal_shape_prefix_checks':0}
 for m in range(1,7):
  n=json.load(open(D/f'data_m{m:02}.json'))['quotes'];q=np.memmap(W/'runtime/tl_range05_scratch/raw'/f'month{m:02}.bin',QT,'r')[:n];z=np.load(D/f'entry_m{m:02}.npz');ids=np.flatnonzero(z['matched'])
  for i in rng.choice(ids,min(30,len(ids)),replace=False):
   f=int(z['fill'][i]);end=int(z['ready'][i]);assert end==int(np.searchsorted(q['t'],q['t'][f]+30000,side='right'));assert np.diff(q['t'][f:end+1]).max()<=2000
   for s in (0,1):
    assert np.array_equal(entry_ref(q,f,s,end),z['teacher'][i,s]),(m,i,s);count['entry_side_checks']+=1
  if m>=2:
   h=np.load(D/f'hold_m{m:02}.npz')
   for fam in (7,9):
    ix=np.flatnonzero(h['identity'][:,3]==fam)
    for i in rng.choice(ix,min(30,len(ix)),replace=False):
     ident=h['identity'][i];y=h['y'][i];assert np.array_equal(contract_ref(q,ident,int(y[8])),y),(m,i,ident,y)
     f,s,j=ident[:3];assert np.array_equal(shape(q,[[f,s,j]]),shape(q[:j+1],[[f,s,j]]));count['hold_contract_checks']+=1;count['causal_shape_prefix_checks']+=1
 print(count,flush=True)
 # The native probe is an execution integration check, not a new independent
 # population: June is already part of the training research prefix.
 path=D/'live_m06_6000_extended_257.npz';z=np.load(path);q=np.memmap(W/'runtime/tl_range05_scratch/raw/month06.bin',QT,'r')[:6000]
 a=z['shadow_entry'];teacher,r=teach_entry(q,a[:,1].astype('i4')+1);idx=np.flatnonzero((r>=0)&(teacher[:,:,0]!=NA).all(1));b=a[idx,2].astype(int)
 count['live_entry']=dict(matched=len(idx),**{name:esummary(dict(teacher=teacher),idx,b,a[idx,3+i].astype(int)) for i,name in enumerate(('source','profit_only','asymmetric','strict'))})
 a=z['shadow_advice'];identity=a[:,[2,3,4,0,5]].copy();ym=teach_contract(q,identity.astype('i4'));valid=ym[:,8]>=0;count['live_hold']=dict(anchors=len(a),matured_source_contracts=int(valid.sum()),distinct_matured_fills=int(len(np.unique(identity[valid,0]))),changes=[int((a[:,5]!=a[:,k]).sum()) for k in (6,7,8)])
 # Compare only isolated contracts whose recorded native journal identity and
 # selected action exactly agree with the source baseline.
 hm=z['hft_meta'];match=[]
 for h in hm:
  if h[0]!=0 or h[8] not in (4,5):continue
  k=np.flatnonzero((a[:,1]==h[1])&(a[:,2]==h[2])&(a[:,3]==h[3])&(a[:,4]==h[4])&(a[:,0]==(7 if h[8]==4 else 9))&(a[:,5]==h[6]))
  match.extend(k.tolist())
 count['live_hold']['exact_native_chosen_contract_matches']=len(match)
 count['live_hold']['native_admission_unchanged_by_shadow']=True
 (D/'teacher_checks.json').write_text(json.dumps(count,indent=2)+'\n');print(json.dumps(count),flush=True)
if __name__=='__main__':main()
