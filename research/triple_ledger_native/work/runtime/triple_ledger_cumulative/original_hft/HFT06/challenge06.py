from run06 import *
import run06 as M
def fast_replay(q,z,p,threshold=.15,prob=.25,mode=0,roles=(0,1),refpred=None):
 # priority queue at observed decision points; chosen contracts execute unless higher target progression is authorized.
 n=len(z['f']);row=np.full(n,-1,'i4');ac=np.full(n,-1,'i4');fo=z['bf'].copy();val=z['bv'].copy();k=z['bk'].copy();cf=np.zeros(n,'f4');reqout=np.full(n,-26501,'i4');progress=np.zeros(n,'i2');first=np.full(n,-1,'i4');firsta=first.copy();books=[collections.deque() for _ in range(4)];corr=[collections.deque() for _ in range(4)];pending=[];seq=0;stats=np.zeros(4,'i8');ev=[];t=q['t']
 for i in range(n):
  l,h=z['off'][i:i+2];r=z['r'][i];a=z['f'][i];br=a+r if r>0 and a+r<len(q) and t[a+r]-t[a]<CUT else -26501;reqout[i]=br
  if l<h:heapq.heappush(ev,(int(z['ord'][l]),i,l,-1))
 if threshold>=1e5:return dict(row=row,act=ac,fo=fo,val=val,k=k,cf=cf,req=reqout,progress=progress,stats=stats,firsta=firsta)
 def finish(i,h):
  nonlocal seq
  if h<0:return
  g=int(z['gr'][h]);anchor=int(z['ord'][h]);cash=int(val[i,0]);known=bool(k[i,0]);m=int(fo[i,0]);trend=float(z['trend'][h]);mark=float(z['x'][h,0]);age=int(z['age'][h]);rec=(trend,mark,age,cash,int(t[m]-t[anchor]) if known else 30000,known)
  # unresolved records mature only at full witness; never before exit outcome known
  if known or z['wit'][i]>=0:
   mat=m if known else int(z['wit'][i]);seq+=1;heapq.heappush(pending,(mat,seq,0,g,rec))
  if z['wit'][i]>=0 and z['opt'][i]>=anchor and known and z['optv'][i]>max(0,cash):
   j=int(z['opt'][i]);seq+=1;heapq.heappush(pending,(int(z['wit'][i]),seq,1,g,(trend,mark,age,int(z['optv'][i]),int(t[j]-t[anchor]),True)))
 while ev:
  j,i,h,comm=heapq.heappop(ev);g=int(z['gr'][h]);now=int(t[j]);mark=float(z['x'][h,0]);role=g%2
  while pending and pending[0][0]<j:
   mat,_,b,gg,rec=heapq.heappop(pending);(corr if b else books)[gg].append((int(t[mat]),rec));stats[b]+=1
  for book in (books[g],corr[g]):
   while book and now-book[0][0]>180000:book.popleft()
  if first[i]<0:first[i]=h
  # no change after reference signal unless a contract already committed. signal at this quote is observable.
  ref=z['r'][i];refdue=ref>0 and j>=z['f'][i]+ref
  target=np.r_[0,TAR].astype(float);target[6]=target[12]=mark*100+25
  cand=np.arange(1,A);valid=(target[cand]>mark*100+10)&(p[h,cand,4]>=.94)
  if role==1:valid&=target[cand]>=100
  else:valid&=(target[cand]<=100)|(target[cand]==mark*100+25)
  if mode>=4:
   # Proactive substantial target nomination, rather than generic earlier closure.
   if role==1:valid&=target[cand]>=200
   elif mode==5:valid&=False
   else:valid&=(target[cand]>=0)&(target[cand]<=100)
   # A target contract requires a genuine probability of arriving, not just a favorable terminal timer outcome.
   if comm<0 and not refdue:valid&=(p[h,cand,0]-refpred[h]>=threshold)
  if comm>=0:
   prev=float(TAR[(comm-1)%6]);valid&=target[cand]>max(mark*100+10,prev+10)
  # no fixed pre-exit comparison with hindsight reference cash; learn direct value versus immediate.
  pr=p[h,cand,1].copy();score=p[h,cand,0]-p[h,0,0]+.12*(p[h,cand,3]-p[h,0,3]);
  if mode in (1,2,3,4,6) and np.any(valid):
   # overlapping clocks, context-weighted realized exit distributions. Corrective positive-only supplies suggestions, not calibrated denominator.
   for wi,w in enumerate(W):
    weight=[.4,.3,.2,.1][wi];s0=np.zeros(12);sw=0.;c0=np.zeros(12);cw=0.
    for which,book in enumerate((books[g],corr[g])):
     if which and mode==1:continue
     for mt,rec in reversed(book):
      if now-mt>w:break
      tr,mk,ag,ca,dt,ok=rec;ww=np.exp(-abs(mk-mark))* (1 if tr==z['trend'][h] else .25)*np.exp(-abs(ag-z['age'][h])/5000)
      if not ok:continue
      succ=(ca>=target[cand])&(dt<=np.where(cand<=6,2000,26500-z['age'][h]))&(dt>=0)
      if which:cw+=ww;c0+=ww*succ
      else:sw+=ww;s0+=ww*succ
    if sw:pr+=weight*(s0-pr*sw)/(sw+12);stats[2]+=1
    if cw:score+=weight*.15*c0/(cw+12);stats[3]+=1
  score+=.08*(pr-p[h,cand,1]);valid&=(pr>=prob)&(score>=threshold)&(role in roles)
  if np.any(valid):
   a=int(cand[np.argmax(np.where(valid,score,-1e9))]);r=int(z['req'][h,a]);row[i]=h;ac[i]=a;cf[i]=pr[a-1];reqout[i]=r;fo[i]=z['fo'][h,a];val[i]=z['val'][h,a];k[i]=z['k'][h,a];
   if firsta[i]<0:firsta[i]=a
   if comm>=0:progress[i]+=1
   # mode 3/4: progression at actual observed crossing, not at hypothetical fill. Require new higher target.
   if mode in (3,4,5,6) and r>=0 and r>j and z['arr'][h,a]>=0:
    hh=int(np.searchsorted(z['ord'][z['off'][i]:z['off'][i+1]],r))+z['off'][i]
    if hh<z['off'][i+1] and z['ord'][hh]==r:heapq.heappush(ev,(r,i,hh,a));continue
   finish(i,h);continue
  if comm>=0:finish(i,int(row[i]));continue
  if refdue or h+1>=z['off'][i+1]:finish(i,first[i]);continue
  heapq.heappush(ev,(int(z['ord'][h+1]),i,h+1,-1))
 return dict(row=row,act=ac,fo=fo,val=val,k=k,cf=cf,req=reqout,progress=progress,stats=stats,firsta=firsta)

def run(m):
 q=R.raw(m);g=V.gap(q);f,s,r=V.read(m,R.CF[0],q,g);mod=np.load(D/f'model_{m}.npz');tc=mod['teacher'];checks=0;rows=[];out={}
 for stage in [0,1,2]:
  ix=M.alloc(q,f,m,0,stage);z=M.prepare(q,f,s,r,ix);p=M.predict(z,tc,mod['co2'],2);rp=M.predref(z,tc,mod['refco']);out={'ix':ix};old=np.load(D/f'req_{m}_0_{stage}.npz') if stage<2 else None
  for nm,mode in [('challenge_target',5),('challenge_dual',4)]:
   o=fast_replay(q,z,p,.30,.35,mode,refpred=rp);req=o['req'];out[nm]=req;out[nm+'_act']=o['act'];out[nm+'_progress']=o['progress'];out[nm+'_conf']=o['cf'];ss=M.score(q,z,o)
   if old is not None:
    np.testing.assert_array_equal(ix,old['ix']);np.testing.assert_array_equal(req,old[nm]);np.testing.assert_array_equal(o['act'],old[nm+'_act']);checks+=len(ix)
   else:
    rows.extend(dict(policy=nm,**x) for x in ss);tr=req>=0;rt=np.where(tr,q['t'][np.maximum(req,0)],q['t'][z['f']]-req-1);start=np.where(tr,req+1,np.searchsorted(q['t'],rt,side='right'))
    for li,l in enumerate(LAT):
     e=np.maximum(start,np.searchsorted(q['t'],rt+l));ee=np.minimum(e,len(q)-1);age=q['t'][ee]-q['t'][z['f']];ok=(e<len(q))&(g[ee]==g[z['f']])&(age<30000);v=np.where(z['s']==0,q['b'][ee]-q['a'][z['f']]-2,q['b'][z['f']]-q['a'][ee]-2);assert ss[li]['known']==ok.sum() and ss[li]['cash']==v[ok].sum()
  if old is not None:old.close()
 pd.DataFrame(rows).assign(month=m,ci=0,stage=2).to_csv(D/f'challenge_score_{m}.csv',index=False);np.savez_compressed(D/f'challenge_req_{m}.npz',**out);(D/f'challenge_qa_{m}.json').write_text(json.dumps(dict(n=len(ix),parity=checks,checks=6,sha=R.sha(D/f'challenge_req_{m}.npz'))));print('CHALLENGE',m,len(ix),checks,flush=True)
if __name__=='__main__':run(int(sys.argv[1]))
