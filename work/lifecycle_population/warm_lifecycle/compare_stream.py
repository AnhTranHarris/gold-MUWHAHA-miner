"""Canonical identity-based, complete evidence comparison across block shapes."""
import pathlib,hashlib,json
import numpy as np
D=pathlib.Path(__file__).resolve().parent
A=D/'full30k_A';B=D/'delivery30k_v3'
def eq(a,b):return a.shape==b.shape and a.dtype==b.dtype and a.tobytes()==b.tobytes()
def key(row,n):return tuple(map(int,row[:n]))
def account(A,B):
 with np.load(A/'m08_30000_downstream_account.npz') as a,np.load(B/'m08_30000_downstream_account.npz') as b:
  ra,rb=a['records'],b['records'];lookup={key(r,3):i for i,r in enumerate(rb)}
  ids=set(map(lambda r:key(r,3),ra))==set(lookup)
  counts=dict(records=len(ra),candidate_records=len(rb),identities_equal=ids,path_fields_exact=0,path_fields_different=0,record_fields_different=0)
  for i,r in enumerate(ra):
   j=lookup.get(key(r,3))
   if j is None:continue
   counts['record_fields_different']+=int(not eq(r,rb[j]))
   for k in a.files:
    if not k.startswith(f'{i}_'):continue
    k2=f'{j}_'+k.split('_',1)[1]
    counts['path_fields_exact' if k2 in b and eq(a[k],b[k2]) else 'path_fields_different']+=1
  def lanes(z,records):
   return {str(z[k]):tuple(sorted(key(records[i],3) for i in z[k.replace('_key','_paths')])) for k in z.files if k.startswith('lane_') and k.endswith('_key')}
  counts['recipient_lane_paths_equal']=lanes(a,ra)==lanes(b,rb)
  return counts
def early(A,B):
 with np.load(A/'m08_30000_downstream_early.npz') as a,np.load(B/'m08_30000_downstream_early.npz') as b:
  ra,rb=a['meta'],b['meta'];lookup={key(r,4):i for i,r in enumerate(rb)}
  ids=set(key(r,4) for r in ra)==set(lookup)
  d=dict(records=len(ra),candidate_records=len(rb),identities_equal=ids,fields_exact=[],fields_different=[],lane_paths_different=[])
  if ids:
   ix=np.array([lookup[key(r,4)] for r in ra])
   for k in a.files:
    if k.startswith('lane_'):
     if sorted(key(ra[i],4) for i in a[k])!=sorted(key(rb[i],4) for i in b[k]):d['lane_paths_different'].append(k)
    elif len(a[k].shape) and len(a[k])==len(ra):
     d['fields_exact' if eq(a[k],b[k][ix]) else 'fields_different'].append(k)
    else:d['fields_exact' if eq(a[k],b[k]) else 'fields_different'].append(k)
  return d
def menus(folder):
 out={}
 for p in sorted((folder/'m08_30000_menus').glob('*.npz')):
  with np.load(p) as z:
   for i,(f,s) in enumerate(zip(z['fills'],z['side'])):
    h=hashlib.sha256()
    def add(x):
     h.update(str(x.shape).encode());h.update(str(x.dtype).encode());h.update(x.tobytes())
    lo,hi=z['off7'][i:i+2];al,ah=z['h7off'][lo],z['h7off'][hi]
    for k in ('j7','ch7','h7trend'):add(z[k][lo:hi])
    add(z['h7off'][lo:hi+1]-al);add(z['h7act'][al:ah]);add(z['h7pred'][al:ah])
    lo,hi=z['off9'][i:i+2]
    for k in ('j9','score9','pred9','mask9'):add(z[k][lo:hi])
    lo,hi=z['offE'][i:i+2]
    for k in ('jE','eventE','forecastE'):add(z[k][lo:hi])
    k=(int(f),int(s));assert k not in out;out[k]=h.hexdigest()
 return out
def main():
 a,b=menus(A),menus(B)
 d=dict(account=account(A,B),early=early(A,B),menus=dict(reference_fills=len(a),candidate_fills=len(b),identities_equal=a.keys()==b.keys(),exact=sum(a[k]==b[k] for k in a.keys()&b.keys()),different=sum(a[k]!=b[k] for k in a.keys()&b.keys())))
 r=json.load(open(B/'receipt.json'));d['rolling_native']=r['ln']['rolling_native'];d['streaming']=r['ln']['original_lifecycle_recipients']['streaming'];d['trades_exact']=(A/'trades.csv').read_bytes()==(B/'trades.csv').read_bytes();d['elapsed_s']=r['elapsed_s'];d['qps']=30000/r['elapsed_s']
 (D/'stream_comparison.json').write_text(json.dumps(d,indent=2));print(json.dumps(d,indent=2))
if __name__=='__main__':main()
