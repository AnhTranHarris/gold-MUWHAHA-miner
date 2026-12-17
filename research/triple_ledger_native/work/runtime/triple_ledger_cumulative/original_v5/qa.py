from pathlib import Path
import numpy as np,pandas as pd,hashlib,json,subprocess
O=Path(__file__).parent;T=Path('/tmp/aovl5');P=Path('/tmp/aovl2');D=np.dtype([('id','<i8'),('t','<i8'),('decision_t','<i8'),('f','<i4'),('kind','<i4'),('complete','<i4'),('gap','<i4'),('y','<f4',(2,12)),('x','<f4',(228,))]);Q=np.dtype([('t','<i8'),('b','<i4'),('a','<i4')]);R=np.dtype([('decision','<i8'),('fill','<i8'),('ordinal','<i4'),('ready','<i4'),('strict15','<i4'),('strict30','<i4'),('x','<f4',(105,)),('y','<i4',(2,5))],align=True);pins=json.loads(Path('/mnt/data/AOVL30_v2/quote_pins.json').read_text());rng=np.random.default_rng(43);out=[];source=[]
for m in range(1,10):
 p=P/'raw'/f'month{m:02}.bin';h=hashlib.file_digest(p.open('rb'),'sha256').hexdigest();assert h==pins[str(m)]['sha256'];q=np.memmap(p,Q,'r');assert len(q)==pins[str(m)]['rows'];source.append(dict(month=m,quotes=len(q),sha256=h));r=np.memmap(P/'work'/f'rows{m:02}.bin',D,'r');x=np.memmap(T/f'seq{m:02}.bin','f4','r',shape=(len(r),210));ix=np.sort(rng.choice(np.arange(min(len(r),4000)),100,replace=False));r[ix].tofile(T/'qa_rows.bin');q[:int(r['f'][ix].max())].tofile(T/'qa_quotes.bin');subprocess.run([str(T/'seq'),str(T/'qa_quotes.bin'),str(T/'qa_rows.bin'),str(T/'qa_seq.bin')],check=True,capture_output=True);z=np.fromfile(T/'qa_seq.bin','f4').reshape(-1,210);assert np.array_equal(z,x[ix]);fields=0;checks=0;f=np.load(T/f'pred{m}.npz')['f'];
 for k in range(3):
  tr=np.memmap(T/f'trans{m:02}-{k}.bin',R,'r');ix=rng.choice(len(tr),100,replace=False)
  for j in ix:
   d=int(f[j])-1;t0=int(q['t'][d]);sp=int(q['a'][d]-q['b'][d]);lim=[1000,3000,5000][k];found=-1
   for v in range(d+1,len(q)-1):
    dt=int(q['t'][v])-t0
    if dt>lim+2000 or q['t'][v]-q['t'][v-1]>2000:break
    trigger=dt>=lim if k<2 else dt<=lim and (abs(int(q['a'][v]+q['b'][v]-q['a'][d]-q['b'][d]))>=max(10,sp) or 4*(q['a'][v]-q['b'][v])<=3*sp)
    if trigger:found=v+1;break
    if k==2 and dt>lim:break
   assert found==tr['ordinal'][j];checks+=1
   if found<0:continue
   assert tr['decision'][j]==q['t'][found-1] and tr['fill'][j]==q['t'][found];t=int(q['t'][found]);end=np.searchsorted(q['t'],t+30000,side='right');qt=q[found+1:end];tt=qt['t']-t
   for s in range(2):
    mark=qt['b']-q['a'][found]-2 if s==0 else q['b'][found]-qt['a']-2;early=mark[tt<=15000];late=mark[tt>=15000];expect=[early.max(initial=-100000),mark.max(initial=-100000),late.max(initial=-100000),early[-1] if len(early) else -100000,mark[-1] if len(mark) else -100000];assert np.array_equal(expect,tr['y'][j,s]);fields+=5
 out.append(dict(month=m,feature_prefix_values=21000,transition_trigger_checks=checks,transition_label_values=fields))
pd.DataFrame(out).to_csv(O/'scalar_prefix_qa.csv',index=False);pd.DataFrame(source).to_csv(O/'source_receipt.csv',index=False);print(pd.DataFrame(out).sum(numeric_only=True))
