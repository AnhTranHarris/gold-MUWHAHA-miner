from study import *
import hashlib

def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(4<<20),b''):h.update(b)
 return h.hexdigest()
def qa():
 pins={};p=P.parent/'LN30_REMEDIATION/LN30_EMERGENCY_REMEDIATION_NO_PROMOTION_20261126.zip'
 with zipfile.ZipFile(p) as z:
  man=json.loads(z.read('MANIFEST.json'));assert z.testzip() is None;assert all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in man.items())
 pins[str(p.relative_to(P.parent))]=sha(p);prov=json.loads((Q/'provenance.json').read_text());orig=json.loads((Q/'source_pins.json').read_text());
 for p in P.parent.glob('R9_*OUTCOME*20261122.zip'):
  v=sha(p);assert v==orig[p.name];pins[p.name]=v
 for m in range(1,10):
  f=Q/f'month{m:02}.bin';v=sha(f);assert v==prov['months'][str(m)]['extracted_binary_sha256'];pins[str(f.relative_to(P.parent))]=v;f=Q/f'target{m:02}.txt';pins[str(f.relative_to(P.parent))]=sha(f)
  if m>=5:
   f=P.parent/'LN29/work'/f'expert{m:02}.bin';pins[str(f.relative_to(P.parent))]=sha(f)
 (R/'source_pins.json').write_text(json.dumps(pins,indent=2))
 q=np.memmap(Q/'month05.bin',DT,mode='r');a=np.array(q[:160000]);i=np.r_[0,np.flatnonzero(a['t'][1:120000]//500!=a['t'][:119999]//500)+1].astype('u4');ids=W/'qa_ids.bin';i.tofile(ids);p=W/'qa_short.bin';r=W/'qa_long.bin';s=W/'qa_perturbed.bin';a[:120000].tofile(p);a.tofile(r);a['b'][120000:]+=2000;a['a'][120000:]+=2000;a.tofile(s);out={}
 for name,dim in [('quote_geometry',170),('episode',156)]:
  res=[subprocess.check_output([str(W/name),str(z),str(ids)],stderr=subprocess.DEVNULL) for z in [p,r,s]];assert res[0]==res[1]==res[2] and len(res[0])==len(i)*dim*4;out[name]=len(i)
 for z in [p,r,s,ids]:z.unlink()
 (R/'source_qa.json').write_text(json.dumps(dict(parent_manifest=len(man),source_pins=len(pins),prefix=out),indent=2));print('source QA',len(man),len(pins),out,flush=True)
def grade():
 subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror',str(P.parent/'LN29/independent_grade.cpp'),'-o',str(W/'grade')],check=True);rows=[]
 for p in sorted(R.glob('*proposals*.csv.gz')):
  m=int(p.name.split('.csv')[0][-2:]);d=pd.read_csv(p);tmp=W/'grade_input.txt';np.savetxt(tmp,d[['fill_time_msc','side','target_id']].to_numpy('i8'),fmt='%d');o=subprocess.check_output([str(W/'grade'),str(Q/f'target{m:02}.txt'),str(tmp)],text=True).split();n,h,l=map(int,o);assert n==len(d) and h==int((d.target_id>=0).sum());rows.append(dict(file=p.name,month=m,proposals=n,correct=h,late=l))
 pd.DataFrame(rows).to_csv(R/'independent_regrade.csv',index=False);print('independent regrades',len(rows),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='inputs':qa()
 else:grade()
