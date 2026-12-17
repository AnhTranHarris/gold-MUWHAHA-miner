from posterior import *
import hashlib

def run(cmd,path):
 with path.open('wb') as f:subprocess.run(list(map(str,cmd)),stdout=f,check=True)
 return np.fromfile(path,'f4').reshape(-1,F)

# Prefix and online tests, real contiguous chronological quotes and candidate events.
report=[]
for m in (5,6,7,8,9):
 z=np.load(U/f'meta{m:02}.npz');n=6000;t=z['t'][:n+1000];p=z['base'][:n+1000];q=np.memmap(Q/f'month{m:02}.bin',DT,'r');k=np.searchsorted(q['t'],t[n-1],side='right');k2=np.searchsorted(q['t'],t[-1]+25000,side='right');c=np.empty(len(t),CD);c['t']=t;c['p']=p;c.tofile(W/'qa_c.bin');c[:n].tofile(W/'qa_cp.bin');q[:k].tofile(W/'qa_qp.bin');q[:k2].tofile(W/'qa_q.bin');qq=q[:k2].copy();qq['b'][k:]+=12345;qq['a'][k:]+=12345;qq.tofile(W/'qa_q2.bin');
 a=run([W/'corrective',W/'qa_qp.bin',W/'qa_cp.bin'],W/'qa_a.bin');b=run([W/'corrective',W/'qa_q.bin',W/'qa_c.bin'],W/'qa_b.bin');c2=run([W/'corrective',W/'qa_q2.bin',W/'qa_c.bin'],W/'qa_c2.bin');o=run([W/'online',W/'qa_qp.bin',W/'qa_cp.bin'],W/'qa_o.bin');assert np.array_equal(a,b[:n]);assert np.array_equal(a,c2[:n]);err=float(np.max(np.abs(a-o)));assert err<1e-5,err
 # Posterior-state causality test: no ready time > current event allowed; perturb both future scores and future paths.
 for tag,windows in [('',(15000,120000)),('fast',(5000,30000))]:
  raw=np.memmap(W/f'raw{tag}{m:02}.bin',RAW,'r',shape=(len(z['t']),3))[:n+1000];post=np.load(W/f'postscore{tag}{m:02}.npy')[:n+1000];i=np.searchsorted(q['t'],t,side='right')-1;bi=q['b'][i];ak=q['a'][i];entry=np.ascontiguousarray(raw['entry']);ready=np.ascontiguousarray(raw['ready']);price=np.stack([raw['b'],raw['a']],axis=-1);val=np.stack([raw[x] for x in ('end','mfe','mae','u')],axis=2);a0=state(t[:n],p[:n],entry[:n],ready[:n],price[:n],val[:n],post[:n],bi[:n],ak[:n],*windows);a1=state(t,p,entry,ready,price,val,post,bi,ak,*windows);v=ready>t[n-1];post2=post.copy();post2[v]=.999;val2=val.copy();val2[v]=1999;a2=state(t,p,entry,ready,price,val2,post2,bi,ak,*windows);assert np.array_equal(a0,a1[:n]) and np.array_equal(a0,a2[:n]);report.append(dict(month=m,tag=tag or 'slow',rows=n,posterior_prefix=True))
 report.append(dict(month=m,tag='economic',rows=n,native_prefix=True,online_exact=bool(np.array_equal(a,o)),max_error=err));print(report[-1],flush=True)
# Independent native regrade.
subprocess.run(['g++','-O3','-std=c++17',str(P.parent/'LN29/independent_grade.cpp'),'-o',str(W/'grade')],check=True)
for file in sorted(R.glob('*_proposals*.csv.gz')):
 m=int(file.name[-9:-7]);d=pd.read_csv(file);d[['fill_time_msc','side','target_id']].to_csv(W/'qa_proposals.txt',sep=' ',header=False,index=False);s=subprocess.check_output([str(W/'grade'),str(Q/f'target{m:02}.txt'),str(W/'qa_proposals.txt')],text=True);n,correct,late=map(int,s.split());assert n==len(d) and correct==int((d.target_id>=0).sum());report.append(dict(file=file.name,proposals=n,correct=correct,late=late,independent_grade=True))
(R/'qa.json').write_text(json.dumps(report,indent=2));print('qa',len(report),flush=True)
for p in W.glob('qa_*'):p.unlink()
