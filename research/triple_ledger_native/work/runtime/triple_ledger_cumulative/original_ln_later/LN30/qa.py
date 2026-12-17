from research import *
import hashlib,zipfile

def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(4<<20),b''):h.update(b)
 return h.hexdigest()
def verify_inputs():
 prov=json.loads((Q/'provenance.json').read_text());pins={};verified=[]
 for m in M:
  f=Q/f'month{m:02}.bin';v=sha(f);assert v==prov['months'][str(m)]['extracted_binary_sha256'];pins[str(f.relative_to(P.parent))]=v;f=Q/f'target{m:02}.txt';pins[str(f.relative_to(P.parent))]=sha(f)
 for f in P.parent.glob('R9_*OUTCOME*20261122.zip'):
  v=sha(f);assert v==json.loads((Q/'source_pins.json').read_text())[f.name];pins[f.name]=v
 for p in [P.parent/'LN_BOTTLENECK_AUDIT/LN29_EMERGENCY_BOTTLENECK_AUDIT_20261126.zip',P.parent/'LN29_HIERARCHICAL_OPPORTUNITY_DISCOVERY_20261126.zip',P.parent/'R9_HYBRIDGATE_ENTRY_ONLY_V14_V15F_SOURCE_20261123.zip']:
  pins[str(p.relative_to(P.parent))]=sha(p)
  with zipfile.ZipFile(p) as z:
   assert z.testzip() is None;n='MANIFEST.json' if 'MANIFEST.json' in z.namelist() else 'PACKAGE_SHA256_MANIFEST.json';man=json.loads(z.read(n));
   # Some legacy manifests use a list or records, rather than a simple hash map. Record CRC and actual archive hash regardless.
   if isinstance(man,dict) and all(isinstance(v,str) and len(v)==64 for v in man.values()):
    assert all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in man.items());verified.append([p.name,len(man)])
   else:verified.append([p.name,'CRC only; legacy manifest structure'])
 (R/'source_pins.json').write_text(json.dumps(pins,indent=2));print('source QA',len(pins),verified,flush=True);return verified

def prefix():
 q=np.memmap(Q/'month05.bin',DT,mode='r');a=np.array(q[:160000]);i=np.r_[0,np.flatnonzero(a['t'][1:120000]//500!=a['t'][:119999]//500)+1].astype('u4');ids=W/'qa_ids.bin';i.tofile(ids);p=W/'qa_short.bin';r=W/'qa_long.bin';s=W/'qa_perturbed.bin';a[:120000].tofile(p);a.tofile(r);a['b'][120000:]+=2000;a['a'][120000:]+=2000;a.tofile(s);out={}
 for name,dim in [('fast',155),('fast_struct',256),('trajectory',144)]:
  res=[subprocess.check_output([str(W/name),str(z),str(ids)],stderr=subprocess.DEVNULL) for z in [p,r,s]];assert res[0]==res[1]==res[2] and len(res[0])==len(i)*dim*4;out[name]=len(i)
 for z in [p,r,s,ids]:z.unlink()
 print('prefix QA',out,flush=True);return out

def grade():
 subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror',str(P.parent/'LN29/independent_grade.cpp'),'-o',str(W/'grade')],check=True);rows=[]
 for p in sorted(R.glob('proposals_*.csv.gz')):
  m=int(p.stem.split('.')[0].split('_')[-1]);d=pd.read_csv(p);tmp=W/'grade_input.txt';np.savetxt(tmp,d[['fill_time_msc','side','target_id']].to_numpy('i8'),fmt='%d');o=subprocess.check_output([str(W/'grade'),str(Q/f'target{m:02}.txt'),str(tmp)],text=True).split();n,h,l=map(int,o);assert n==len(d) and h==int((d.target_id>=0).sum());rows.append(dict(file=p.name,month=m,proposals=n,correct=h,late=l))
 pd.DataFrame(rows).to_csv(R/'independent_regrade.csv',index=False);print('independent regrades',len(rows),flush=True);return len(rows)
if __name__=='__main__':
 if sys.argv[1]=='inputs':
  (R/'source_qa.json').write_text(json.dumps(dict(archives=verify_inputs(),prefix=prefix()),indent=2))
 else:grade()
