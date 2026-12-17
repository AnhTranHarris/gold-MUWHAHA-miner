from develop import *
B=np.dtype([('ord','<i8'),('t','<i8'),('d','<f4'),('c','<f4'),('side','<i4'),('admit','<i4')])
def collect():
 data=[]
 for m in range(1,10):
  q=np.memmap(U/f'month{m:02}.bin',Q,'r');p=np.memmap(W/f'broad_score{m:02}.bin',B,'r');p=p[p['ord']+1<len(q)];t=np.ascontiguousarray(p['t']);assert np.array_equal(t,q['t'][p['ord']]);f=q['t'][p['ord']+1];cal=(t%DAY>=120000)&(f%DAY<DAY-32000)&(f-t<=2000)&(t//DAY%5==0);a=np.c_[p['ord'],t,f,np.zeros((len(t),3),'i8')];data.append((m,a,t,p,cal))
 return data
def score(p,mode):
 # common and directional components estimate the two expected barrier marks.
 # Select by expected reward, optionally reserve a stronger directional margin.
 if mode=='broad':return np.asarray(p['c'],dtype='f8')+np.abs(p['d'].astype('f8'))
 if mode=='directional':return p['c'].astype('f8')+1.75*np.abs(p['d'].astype('f8'))
 raise ValueError(mode)
def main():
 data=collect();target=json.loads((R/'settings.json').read_text())['clean_1.0']['target'];rows=[];settings={}
 for mode in ['broad','directional']:
  for ratio in [1.,.5]:
   cap=round(target*ratio);lo=-10.;hi=10.;cache=[(m,a,t,p,cal,score(p,mode)) for m,a,t,p,cal in data]
   for _ in range(22):
    th=(lo+hi)/2;n=sum(int(cal[admit(t,sc,p['side'],th)].sum()) for m,a,t,p,cal,sc in cache)
    if n>cap:lo=th
    else:hi=th
   name=f'{mode}_{ratio}';settings[name]={'threshold':hi,'target':cap};print(name,hi,flush=True)
   for m,a,t,p,cal,sc in cache:
    ix=admit(t,sc,p['side'],hi);k=np.empty(2*len(ix),K);k['ord']=np.repeat(a[ix,0]+1,2);k['side']=np.tile([1,-1],len(ix));k.tofile(W/'eval_key.bin');subprocess.run(['/tmp/ln40/grade',str(U/f'month{m:02}.bin'),str(W/'eval_key.bin'),str(W/'eval_y.bin')],check=True);y=np.fromfile(W/'eval_y.bin',Y).reshape(-1,2);s=p['side'][ix];rows.extend(dict(month=m,policy=name,**r) for r in grade(a[ix],y,np.arange(len(ix)),s));pd.DataFrame(dict(decision_time_msc=a[ix,1],fill_quote_ordinal=a[ix,0]+1,fill_time_msc=a[ix,2],side=s)).to_csv(R/f'{name}_{m:02}.csv.gz',index=False,compression={'method':'gzip','compresslevel':1})
 df=pd.DataFrame(rows);df.to_csv(R/'broad_monthly.csv',index=False);g=df.groupby(['policy','block']).sum(numeric_only=True).drop(columns='month');n=g.eligible
 for k in ['first50','first100','fast50','adverse50','positive','better']:g[k+'_pct']=100*g[k]/n
 for k in ['30','mae','mfe']:g['mean'+k]=g['sum'+k]/n/100
 for k in ['50','100','reward']:g['mean'+k]=g['sum'+k]/n
 g.to_csv(R/'broad_summary.csv');(R/'broad_settings.json').write_text(json.dumps(settings,indent=2));print(g[['proposals','first50_pct','first100_pct','fast50_pct','mean50','mean100','meanreward','mean30']].to_string(),flush=True)
if __name__=='__main__':main()
