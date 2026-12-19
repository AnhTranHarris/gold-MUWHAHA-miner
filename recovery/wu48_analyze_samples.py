from pathlib import Path
import bisect,collections,subprocess,json,struct,sys
p=Path(sys.argv[1]);maps=[]
for l in (p/'wu48_maps_end.txt').read_text().splitlines():
 t=l.split(maxsplit=5)
 if len(t)<6 or 'x' not in t[1] or not t[5].startswith('/'):continue
 a,b=map(lambda x:int(x,16),t[0].split('-'));maps.append((a,b,int(t[2],16),t[5]))
maps.sort();starts=[r[0] for r in maps]
hits=collections.defaultdict(collections.Counter)
for (ip,) in struct.iter_unpack('Q',(p/'wu48_ips.bin').read_bytes()):
 i=bisect.bisect_right(starts,ip)-1
 if i>=0 and ip<maps[i][1]:
  a,b,off,path=maps[i];hits[path][ip-a+off]+=1
 else:hits['<unmapped>'][ip]+=1
print('Total:',sum(sum(v.values()) for v in hits.values()))
for k,v in sorted(hits.items(),key=lambda x:-sum(x[1].values()))[:25]:print(sum(v.values()),Path(k).name)
for k,v in sorted(hits.items(),key=lambda x:-sum(x[1].values()))[:14]:
 if not Path(k).is_file():continue
 o=subprocess.run(['nm','-n','-C','--defined-only',k],capture_output=True,text=True)
 if o.returncode or not o.stdout:
  o=subprocess.run(['nm','-n','-D','-C','--defined-only',k],capture_output=True,text=True)
 syms=[]
 # executable ELF uses file offset+loadbase when ELF PT_LOAD p_vaddr offset differs.
 # Compute actual image virtual address from ELF executable LOAD segments.
 loads=[]
 for l in subprocess.run(['readelf','-lW',k],capture_output=True,text=True).stdout.splitlines():
  z=l.split()
  if z and z[0]=='LOAD':loads.append(tuple(int(z[i],16) for i in (1,2,4)))
 def virtual(off):
  for start,va,sz in loads:
   if start<=off<start+sz:return va+off-start
  return off
 for l in o.stdout.splitlines():
  z=l.split(maxsplit=2)
  if len(z)==3:
   try:val=int(z[0],16)
   except ValueError:continue
   if z[1] in 'tTwWiI':syms.append((val,z[2]))
 syms.sort();addr=[a for a,b in syms];counts=collections.Counter()
 for off,n in v.items():
  ix=bisect.bisect_right(addr,virtual(off))-1
  sym=syms[ix][1] if ix>=0 else '<unresolved>'
  counts[sym]+=n
 print('\n',Path(k).name,sum(counts.values()))
 for n,c in counts.most_common(10):print(c,n[:210])
