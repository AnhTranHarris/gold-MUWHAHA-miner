"""Resolve leaf-IP samples to ELF text symbols; no call-stack attribution."""
import bisect, collections, json, pathlib, re, subprocess, sys, struct
prefix=pathlib.Path(sys.argv[1])
rows=[];maps=[]
for row in prefix.with_suffix('.maps').read_text().splitlines():
 a=row.split(maxsplit=5)
 if len(a)<6 or 'x' not in a[1]:continue
 lo,hi=map(lambda s:int(s,16),a[0].split('-'));off=int(a[2],16);maps.append((lo,hi,off,a[5]))
maps.sort();starts=[r[0] for r in maps]
data=prefix.with_suffix('.ips').read_bytes()
raw=collections.Counter(struct.unpack('<'+'Q'*(len(data)//8),data));byfile=collections.defaultdict(collections.Counter)
for ip,cnt in raw.items():
 ix=bisect.bisect_right(starts,ip)-1
 if ix<0 or ip>=maps[ix][1]:byfile['[unmapped]'][ip]+=cnt;continue
 lo,hi,off,path=maps[ix];byfile[path][ip-lo+off]+=cnt
def run(args):
 r=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
 return r.stdout
def syms(path):
 if not pathlib.Path(path).is_file():return [],[]
 code=run(['readelf','-lW',path]);seg=[]
 for line in code.splitlines():
  a=line.split()
  if len(a)>6 and a[0]=='LOAD':
   off,va,pa,sz,mem=[int(v,16) for v in a[1:6]]
   if 'E' in a[6:-1]:seg.append((off,off+sz,va-off))
 funcs={}
 for cmd in (['nm','-anS','--defined-only',path],['nm','-DnS','--defined-only',path]):
  for line in run(cmd).splitlines():
   a=line.split(maxsplit=3)
   if len(a)!=4 or a[2] not in 'tTwWiI':continue
   try:va=int(a[0],16);size=int(a[1],16)
   except ValueError:continue
   for lo,hi,shift in seg:
    f=va-shift
    if lo<=f<hi and size:
     if f not in funcs or size>funcs[f][0]: funcs[f]=(size,a[3])
     break
 keys=sorted(funcs)
 return keys,[funcs[k] for k in keys]
allrows=[];files=[]
for path,counts in byfile.items():
 starts,ss=syms(path);named=collections.Counter()
 for off,cnt in counts.items():
  j=bisect.bisect_right(starts,off)-1
  if j>=0 and off<starts[j]+ss[j][0]:name=ss[j][1]
  else:name='[unresolved text]'
  named[name]+=cnt
 demangled=run(['c++filt']+list(named)).splitlines() if named else []
 for (k,v),d in zip(named.items(),demangled):allrows.append(dict(module=path,symbol=d,samples=v))
 files.append(dict(module=path,samples=sum(counts.values())))
total=sum(raw.values())
assert sum(r['samples'] for r in allrows)==total
out=dict(total=total,modules=sorted(files,key=lambda r:-r['samples']),functions=sorted(allrows,key=lambda r:-r['samples']))
prefix.with_suffix('.resolved.json').write_text(json.dumps(out,indent=2)+'\n')
def name(p):
 parts=p.split('/')
 return '/'.join(parts[-2:]) if len(parts)>1 else p
print('samples',total,'\nMODULES:')
for r in out['modules'][:25]:print(f"{r['samples']:5} {r['samples']/total:6.1%} {name(r['module'])}")
print('\nFUNCTIONS:')
for r in out['functions'][:70]:print(f"{r['samples']:5} {r['samples']/total:6.1%} {name(r['module']):45} {r['symbol'][:220]}")
