from integrate import *
import hashlib,subprocess
QD=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);AD=np.dtype([('t','<i8'),('score','<f4'),('role','<f4'),('parent','<f4'),('side','i1'),('pside','i1')]);OUT=np.dtype([('idx','<i8'),('side','i1'),('channel','i1')]);
def verify_context():
 pins=json.loads((P.parent/'LN26/results/cache_fingerprints.json').read_text());out={}
 for n,h in pins.items():
  if n.startswith('LN_COOP/') and '/raw' in n:
   assert sha(P.parent/n)==h,n;out[n]=h
 (R/'context_source_pins.json').write_text(json.dumps(out,indent=2));return len(out)
def raw_qa():
 q=np.memmap(Q/'month01.bin',dtype=QD,mode='r');n=120000;z=q[:n].copy();t=z['t'][-1];k=np.searchsorted(q['t'],t,side='left');z=q[:k].copy();path=W/'prefix.bin';z.tofile(path);orig=load(1);i=np.searchsorted(orig['t'],z['t'][-1],side='left');
 def scan(p):return np.frombuffer(subprocess.check_output([str(W/'clock'),str(p)]),dtype=DT)
 a=scan(path);assert np.array_equal(a,orig[:len(a)]);suffix=q[k:k+5000].copy();suffix['b']+=1000;suffix['a']+=1000;np.concatenate([z,suffix]).tofile(path);b=scan(path);assert np.array_equal(a,b[:len(a)]);path.unlink();return dict(prefix_quotes=len(z),prefix_events=len(a),future_suffix_perturbation=True)
def score_qa():
 out=[];models=[lgb.Booster(model_file=str(R/(n+'.lgb'))) for n in ['direct','arrival','direction','role']]
 for m in range(1,10):
  x=load(m);b=scores(m);ix=np.arange(0,len(x),max(1,len(x)//1000));xx=np.ascontiguousarray(x['x'][ix]);p=models[0].predict(xx,num_threads=2)[:,1:];h=models[1].predict(xx,num_threads=2);d=models[2].predict(xx,num_threads=2);r=models[3].predict(xx,num_threads=2);p=np.column_stack([p,h*d,h*(1-d),r]);e=float(np.max(np.abs(p-b['p'][ix])));assert e<1e-6;out.append(dict(month=m,rows=len(ix),error=e))
 return out
def decoder_qa():
 sel=json.loads((R/'integration_selected.json').read_text());out=[]
 for name,g in sel.items():
  for m in range(5,10):
   a=arrays2(m,(g['novel'],g['factor']));t,f,v,d,r,ps,pds,ref,leg=a;ix,ds,ch,h,mp=grade(a,g);z=np.empty(len(t),dtype=AD);z['t']=t;z['score']=v;z['role']=r;z['parent']=ps;z['side']=d;z['pside']=pds
   raw=subprocess.check_output([str(W/'admit'),*[str(g[k]) for k in ['threshold','ratio','cd','rearm','conflict']]],input=z.tobytes());c=np.frombuffer(raw,dtype=OUT);assert np.array_equal(c['idx'],ix) and np.array_equal(c['side'],ds) and np.array_equal(c['channel'],ch),(name,m)
   csv=pd.read_csv(R/f'{name}_{m:02}.csv.gz');assert np.array_equal(csv.decision_time_msc,t[ix]);assert np.array_equal(csv.fill_time_msc,f[ix]);assert np.array_equal(csv.side,ds);assert np.array_equal(csv.channel,ch);assert np.array_equal(csv.target_id,np.where(mp>=0,ref[np.maximum(mp,0),0],-1));out.append(dict(name=name,month=m,scored_events=len(t),admissions=len(ix)))
 return out
def regrade():
 out=[]
 for p in sorted(R.glob('*.csv.gz')):
  m=int(p.stem.split('_')[-1].split('.')[0]);a=pd.read_csv(p);tmp=W/'grade_input.txt';np.savetxt(tmp,a[['fill_time_msc','side','target_id']].to_numpy('i8'),fmt='%d');v=subprocess.check_output([str(W/'grade'),str(Q/f'target{m:02}.txt'),str(tmp)],text=True).split();assert int(v[0])==len(a) and int(v[1])==int((a.target_id>=0).sum());out.append(dict(file=p.name,proposals=int(v[0]),correct=int(v[1]),late=int(v[2])));tmp.unlink()
 return out
if __name__=='__main__':
 d=dict(context_pins=verify_context(),raw=raw_qa(),score=score_qa(),decoder=decoder_qa(),independent=regrade());(R/'qa.json').write_text(json.dumps(d,indent=2));print('QA',d['context_pins'],d['raw'],sum(x['rows'] for x in d['score']),sum(x['admissions'] for x in d['decoder']),len(d['independent']),flush=True)
