"""Aggregate sampled program counters across shared objects and exact ELF symbol ranges."""
import argparse,bisect,collections,json,re,subprocess
from pathlib import Path
def analyze(path):
 lines=Path(path).read_text().splitlines();i=next(i for i,l in enumerate(lines) if l.startswith('---SAMPLES---'))
 maps=[]
 for l in lines[:i]:
  row=l.split(None,5)
  if len(row)<5 or 'x' not in row[1]:continue
  a,b=map(lambda s:int(s,16),row[0].split('-'));off=int(row[2],16);file=row[5] if len(row)>5 else '[anonymous]'
  maps.append((a,b,off,file))
 maps.sort();starts=[m[0] for m in maps]
 libs=collections.Counter();symbols=collections.Counter();data={}
 for x in lines[i+1:]:
  ip=int(x,16);j=bisect.bisect_right(starts,ip)-1
  if j<0 or ip>=maps[j][1]:libs['[unmapped]']+=1;continue
  a,b,off,file=maps[j];offset=ip-a+off;name=Path(file).name;libs[name]+=1
  if file not in data:
   rr=[]
   if file.startswith('/') and Path(file).exists():
    for args in (['nm','-n','-S','--defined-only','-C',file],['nm','-D','-n','-S','--defined-only','-C',file]):
     p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
     for line in p.stdout.splitlines():
      z=line.split(None,3)
      if len(z)!=4 or z[2] not in 'tTwWiI':continue
      try:r=(int(z[0],16),int(z[1],16),z[3])
      except ValueError:continue
      if r[1]:rr.append(r)
     if rr:break
   rr.sort();data[file]=([r[0] for r in rr],rr)
  ss,rr=data[file];k=bisect.bisect_right(ss,offset)-1
  s=rr[k][2] if k>=0 and offset<rr[k][0]+rr[k][1] else f'[unknown +0x{offset//4096*4096:x}]'
  symbols[(name,s)]+=1
 return dict(samples=len(lines)-i-1,libraries=[{'library':k,'samples':v} for k,v in libs.most_common()],symbols=[{'library':k[0],'symbol':k[1],'samples':v} for k,v in symbols.most_common()])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('path');p.add_argument('out');a=p.parse_args();r=analyze(a.path);Path(a.out).write_text(json.dumps(r,indent=2)+'\n')
 print('TOTAL',r['samples']);print('LIBRARIES',r['libraries'][:15]);print('HOT NATIVE SYMBOLS')
 for v in r['symbols'][:40]:print(v['samples'],v['library'],v['symbol'][:170])
