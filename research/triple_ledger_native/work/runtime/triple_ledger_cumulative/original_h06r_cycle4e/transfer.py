"""Prior-month, aggregate sufficient-statistic transfer experiment. No trade policy."""
import pathlib, json, numpy as np, pandas as pd
D=pathlib.Path(__file__).resolve().parent
IDX=['age_ms','side','state','horizon_ms','latency_ms'];FULL=IDX+['adverse100','renewal','fib_state','spread_expansion'];CNT=['eligible','known','delta_sum','delta_sq','positive','gain25','loss25','immediate_positive'];TARGETS=['cash','positive','gain','loss','coverage'];NUM=['delta_sum','positive','gain25','loss25','known'];DEN=['known']*4+['eligible']

def group(a,keys):return a.groupby(keys,as_index=False)[CNT].sum()
def predict(a,x,prefix):
 base=group(a,IDX);full=group(a,FULL);x=x.merge(base,on=IDX,how='left',suffixes=('','_base'));x=x.merge(full,on=FULL,how='left',suffixes=('','_full'));base_fallback=np.array([a[n].sum()/max(1,a[d].sum()) for n,d in zip(NUM,DEN)])
 for j,(t,n,d) in enumerate(zip(TARGETS,NUM,DEN)):
  p0=(x[n+'_base'].fillna(0)+100*base_fallback[j])/(x[d+'_base'].fillna(0)+100)
  p1=(x[n+'_full'].fillna(0)+100*p0)/(x[d+'_full'].fillna(0)+100)
  x[prefix+'_base_'+t]=p0;x[prefix+'_ctx_'+t]=p1
 return x.drop(columns=[c for c in x.columns if c.endswith('_base') or c.endswith('_full')])

def main():
 a=[pd.read_csv(D/f'atlas_{m}.csv') for m in range(1,10)];rows=[]
 for i in range(1,9):
  prev=a[i-1];x=a[i][a[i].config!='source'].copy();x=predict(prev[prev.config=='R99 broad'],x,'actual');x=predict(prev[prev.config=='source'],x,'ledger')
  for model in ['actual_base','actual_context','ledger_context','direct25','contrast25']:
   err=pd.DataFrame(index=x.index)
   for t,n,d in zip(TARGETS,NUM,DEN):
    p=x['actual_base_'+t] if model=='actual_base' else x['actual_ctx_'+t] if model=='actual_context' else x['ledger_ctx_'+t] if model=='ledger_context' else .75*x['actual_ctx_'+t]+.25*x['ledger_ctx_'+t] if model=='direct25' else x['actual_ctx_'+t]+.25*(x['ledger_ctx_'+t]-x['ledger_base_'+t]);
    if t!='cash':p=p.clip(0,1)
    sq=x.delta_sq if t=='cash' else x[n];err[t+'_sse']=sq-2*p*x[n]+p*p*x[d]
   y=pd.concat([x[['month','config','state','horizon_ms','latency_ms','known','eligible']],err],axis=1);y['model']=model;rows.append(y.groupby(['month','config','state','horizon_ms','latency_ms','model'],as_index=False).sum())
 out=pd.concat(rows,ignore_index=True);out.to_csv(D/'transfer_monthly.csv',index=False);g=out.groupby(['config','model','horizon_ms','latency_ms'],as_index=False)[['known','eligible']+[t+'_sse' for t in TARGETS]].sum();g['cash_rmse_cents']=np.sqrt(g.cash_sse/g.known)
 for t in TARGETS[1:]:g[t+'_brier']=g[t+'_sse']/g['eligible' if t=='coverage' else 'known']
 g.to_csv(D/'transfer_summary.csv',index=False)
 all_=pd.concat(a,ignore_index=True);g=all_.groupby(['config','age_ms','state','adverse100','renewal','fib_state','spread_expansion','horizon_ms','latency_ms'],as_index=False)[CNT].sum();g.to_csv(D/'cohort_summary.csv',index=False)
 print('complete source count',sum(json.loads((D/f'complete_{m}.json').read_text())['counts']['source'] for m in range(1,10)),'contracts',all_[CNT[:2]].sum().to_dict());print(out.groupby(['config','model'])[['known','eligible','cash_sse','positive_sse','gain_sse','loss_sse','coverage_sse']].sum().assign(rmse=lambda z:np.sqrt(z.cash_sse/z.known),brier=lambda z:z.positive_sse/z.known,gain=lambda z:z.gain_sse/z.known,loss=lambda z:z.loss_sse/z.known,coverage=lambda z:z.coverage_sse/z.eligible)[['rmse','brier','gain','loss','coverage']].round(6).to_string())
if __name__=='__main__':main()
