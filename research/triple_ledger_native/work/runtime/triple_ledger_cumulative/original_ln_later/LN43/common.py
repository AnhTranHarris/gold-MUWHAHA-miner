from prepare import *
FEE=.02
def metrics(y,v,age,mae,status,g):
 v=v[g];a=age[g];l=mae[g];o=y['best'][g]/100.;good=o>0;bad=~good
 return dict(n=len(v),sum_gross=float(v.sum()),sum_oracle=float(o.sum()),sum_mae=float(l.sum()),sum_age=float(a.sum()),positive=int((v>0).sum()),loss200=int((v<=-2).sum()),oracle_positive=int(good.sum()),oracle_nonpositive=int(bad.sum()),sum_capture=float(v[good].sum()),sum_oracle_positive=float(o[good].sum()),sum_loss_regret=float((o[bad]-v[bad]).sum()),sum_exit_nonpositive=float(v[bad].sum()),sum_oracle_nonpositive=float(o[bad].sum()),timely=int(status[g].sum()))
def array_out(y,ix):
 a=y['s'][np.arange(len(y)),ix];return dict(v=a['mark']/100.,age=a['age'],mae=a['mae']/100.,ord=a['ord'],status=(a['ord']>=0)&(a['age']<=30000),stage=ix)
def controls(y):
 d={f'event{j}':dict(v=y['bmark'][:,j]/100.,age=y['bage'][:,j],mae=y['bmae'][:,j]/100.,ord=y['bord'][:,j],status=y['bstatus'][:,j]==1) for j in range(4)}
 d['fixed28']=array_out(y,np.full(len(y),S-1));return d
def entry_features(k,y,mp):
 a=np.zeros((len(k),2),np.float32);a[mp['LN41'],0]=1;a[mp['LN42'],1]=1;return np.column_stack([y['entry'],a,a.reshape(-1,2,2)[:,::-1,:].reshape(-1,2)])
def portfolio(q,k,y,pred,ii,block):
 ii=np.asarray(ii);dec=q['t'][k['ord'][ii]-1];fill=q['t'][k['ord'][ii]];b=np.ones(len(ii),bool) if block=='all' else (dec%DAY>=120000)&(fill%DAY<DAY-32000)&(dec//DAY%5==(0 if block=='cal' else 1));ii=ii[b];ii=ii[np.argsort(k['ord'][ii],kind='stable')];busy=-1;skipped=expired=late=unresolved=gap=0;ledger=[];trades=[]
 for i in ii:
  o=int(k['ord'][i]);s=int(k['side'][i]);if_busy=o-1<busy
  if if_busy:skipped+=1;continue
  if q['t'][o]-q['t'][o-1]>2000:expired+=1;continue
  z=int(pred['ord'][i]);timely=bool(pred['status'][i]);isgap=not bool(y['valid'][i]);gap+=isgap
  if not timely:
   late+=1;z=int(np.searchsorted(q['t'],q['t'][o]+30000,'right'))
   if z>=len(q):unresolved+=1;busy=len(q)+1;ledger.append((i,o,-1,s,np.nan,0,0,isgap));continue
  busy=z;v=(q['b'][z]-q['a'][o] if s==1 else q['b'][o]-q['a'][z])/100.;assert z>o
  if timely:assert abs(v-pred['v'][i])<1e-9
  ledger.append((i,o,z,s,v,int(timely),int(q['t'][z]-q['t'][o]),isgap));trades.append(v)
 v=np.asarray(trades);eq=np.r_[0,np.cumsum(v-FEE)];dd=float(np.max(np.maximum.accumulate(eq)-eq));return dict(proposals=len(ii),admitted=len(ledger),completed=len(v),busy_skipped=skipped,order_expired=expired,deadline_failures=late,terminal_unresolved=unresolved,full_path_unverified=gap,gross=float(v.sum()),net=float((v-FEE).sum()),booked_dd=dd,wins=int((v>FEE).sum())),ledger
