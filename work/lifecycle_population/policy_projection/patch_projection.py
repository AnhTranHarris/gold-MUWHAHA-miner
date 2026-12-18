"""Reuse exact source ABI projections for V9/V10/V11 and event union."""
from pathlib import Path
import sys
P=Path(sys.argv[1]);D=Path(__file__).resolve().parent
def one(s,a,b):
 if s.count(a)!=1:raise RuntimeError((a,s.count(a)))
 return s.replace(a,b,1)
(P/'projection.hpp').write_text((D/'projection.hpp').read_text())
p=P/'aovl_native.hpp';s=p.read_text()
s=one(s,'#include "v67_delta.hpp"','#include "v67_delta.hpp"\n#include "projection.hpp"')
mark='tlv67delta::Cursor<tlv67delta::State7> delta7;'
s=one(s,mark,mark+'''using M9=tlproject::Matrix<V6Row,int32_t,double>;using M10=tlproject::Matrix<V6Row,float,float>;using M11=M10;
 tlproject::Two<M9> mat9;tlproject::Two<M10> mat10;tlproject::Two<M11> mat11;
 struct UnionMatrix {int bundle=-1,last=-1;size_t np=0,ep=0;std::vector<V6Row,tlspool::Allocator<V6Row>> nr;std::vector<EventRow,tlspool::Allocator<EventRow>> er;std::vector<float,tlspool::Allocator<float>> ns,es;};
 tlproject::Two<UnionMatrix> matunion;''')
for v in (9,10,11):
 start=s.index(f' void compute_v{v}(');end=s.index('\n }',start)+3
 old=s[start:end];lines=old.splitlines();idx=next(i for i,l in enumerate(lines) if 'std::vector<V6Row>' in l);loop=next(i for i,l in enumerate(lines) if 'for(auto&p:probes)' in l);assert loop==idx+2
 oracleloop=lines[loop]
 # Original lambda, original prior packet mapping, original current packet mapping.
 tpl=oracleloop[oracleloop.index('add(p.decision'):oracleloop.rindex(');}')+2]
 prior=tpl.replace('&p.v4path','mature?&p.v4path:nullptr')
 # Committed row labels always released separately. Path may remain non-null since hp gates original logic.
 current=lines[loop+1]
 # V11 line includes following static call; extract before ;int n=...
 cur=current[:current.index(';int n=')+1] if v==11 else current
 rest=';'+current[current.index(';int n=')+1:] if v==11 else ''
 if v==11:rest=rest[1:] # starts int n...
 # Only use byte-identical current input; old add lambda remains unmodified.
 labelpath='v9' if v==9 else 'v10'
 index=4 if v==9 else 6
 pre=f'''  auto&cache=mat{v}.get(month);auto&rows=cache.rows;auto&parent=cache.parent;auto&stat=cache.stat;auto&paths=cache.paths;'''
 if v!=9:pre=pre.replace('auto&paths=cache.paths;','')
 block=r'''
  auto bundle=[&](const Probe&p){return aovl_source_month(q[p.decision].t);};
  auto append=[&](const Probe&p,bool mature){if(p.VF_filled!=p.fill)throw std::logic_error("projection parent fill");PRIOR};
  auto refresh=[&](size_t i,const Probe&p,int cut){
   if(cut<0||p.fill>cut||p.v4path.h30<0||p.v4path.h30>cut||p.PATH_ready<0||p.PATH_ready>cut||q[p.fill].t+32000>q[cut].t)return false;
   auto&r=rows[i];r.valid=p.v4path.a30[11];r.y[0]=p.PATH_path[0];r.y[1]=p.PATH_path[IDX];COPY_PATH
   return true;
  };
  tlproject::commit(cache,probes,d,append,bundle,STAGE);tlproject::release(cache,probes,d,refresh);
  tlproject::Tail<decltype(matV.store)::value_type> tail(cache);tlproject::speculative_labels(cache,probes,d,tail,refresh);
  tlproject::speculative_rows(cache,probes,d,append,bundle);
'''
 block=block.replace('VF',f'v{v}').replace('PRIOR',prior).replace('PATH',labelpath).replace('IDX',str(index)).replace('COPY_'+labelpath,'COPY_PATH') # PATH replacement also changed COPY_PATH; correct below
 block=block.replace('COPY_PATH', 'if(r.valid)std::copy(p.v9_path.begin(),p.v9_path.end(),paths.begin()+8*i);' if v==9 else '')
 block=block.replace('STAGE',str(v-9)).replace('matV',f'mat{v}')
 # Fix template type explicitly.
 block=block.replace(f'decltype(mat{v}.store)::value_type',f'M{v}')
 swaps=['rows','parent','stat']+(['paths'] if v==9 else [])
 setup=''.join(f'decltype(cache.{k}) save_{k};{k}.swap(save_{k});' for k in swaps)
 cmp='&&'.join(f'tlproject::{"row_exact" if k=="rows" else "exact"}({k},save_{k})' for k in swaps)
 restore=''.join(f'{k}.swap(save_{k});' for k in swaps)
 # Current source parent arrays are already declared by the original current line.
 curadd=cur[cur.index('add(d,d+1'):]
 parity=f'''  if(const char*check=std::getenv("TL_PROJECTION_PARITY");check&&check[0]=='1'){{{setup}int last=-1;\n{oracleloop}\n  {curadd}\n  if(!({cmp}))throw std::logic_error("V{v} projection mismatch at "+std::to_string(d));{restore}++tlproject::stats[{4*(v-9)+3}];}}'''
 new='\n'.join(lines[:idx]+[pre,lines[idx+1],block,cur,parity]+([rest] if rest else [])+lines[loop+2:])
 s=s[:start]+new+s[end:]
# V11 event union: permanent prefix from each independent stream, latest rows
# always speculative; original merge uses all fields and unchanged policy ABI.
start=s.index(' void event_union(');end=s.index(' void native_event(',start);old=s[start:end];ls=old.splitlines()
assert len(ls)==6,(len(ls),ls)
# old 1st line contains local vector declarations
ls[0]=ls[0][:ls[0].index('std::vector<V6Row>nr;')]+'''auto&c=matunion.get(month);auto&nr=c.nr;auto&ns=c.ns;auto&er=c.er;auto&es=c.es;'''
native=ls[1];orign=ls[2];event=ls[3];orige=ls[4];call=ls[5]
# Native and event lambdas must both exist before committing.
new=ls[0]+'\n'+native+'\n'+event+r'''
  if(c.last>d)throw std::logic_error("union committed frontier reversal");
  for(;c.np<probes.size();++c.np){auto&p=probes[c.np];if(p.fill<0||p.fill>=d)break;if(p.fill==c.last||aovl_source_month(q[p.decision].t)!=month)continue;c.last=p.fill;native(p,false);++tlproject::stats[13];}
  for(;c.ep<v11_events.size();++c.ep){auto&e=v11_events[c.ep];if(e.fill<0||e.fill>=d)break;if(aovl_source_month(q[e.decision].t)!=month)continue;add(e,false);++tlproject::stats[13];}
  ++tlproject::stats[12];tlproject::stats[14]+=nr.size()+er.size();
  size_t n0=nr.size(),s0=ns.size(),e0=er.size(),es0=es.size();int last=c.last;
  for(size_t i=c.np;i<probes.size();++i){auto&p=probes[i];if(p.fill<0||p.fill>d)break;if(p.fill==last||aovl_source_month(q[p.decision].t)!=month)continue;last=p.fill;native(p,false);}if(now)native(*now,true);
  for(size_t i=c.ep;i<v11_events.size();++i){auto&e=v11_events[i];if(e.fill<0||e.fill>d)break;if(aovl_source_month(q[e.decision].t)!=month)continue;add(e,false);}if(event)add(*event,true);
  if(const char*check=std::getenv("TL_PROJECTION_PARITY");check&&check[0]=='1'){
   decltype(c.nr) rn;decltype(c.ns) sn;decltype(c.er) re;decltype(c.es) se;nr.swap(rn);ns.swap(sn);er.swap(re);es.swap(se);int last=-1;
'''+orign+'\n'+orige+r'''
   // EventRow fields occupy 40 bytes including trailing ABI padding (compare fields only).
   bool eq=er.size()==re.size();for(size_t i=0;eq&&i<er.size();++i)eq=!std::memcmp(&er[i],&re[i],40);
   if(!(tlproject::row_exact(nr,rn)&&tlproject::exact(ns,sn)&&eq&&tlproject::exact(es,se)))throw std::logic_error("V11 union projection mismatch at "+std::to_string(d));
   nr.swap(rn);ns.swap(sn);er.swap(re);es.swap(se);++tlproject::stats[15];
  }
'''+call[:call.rindex('}')]+'''
  nr.resize(n0);ns.resize(s0);er.resize(e0);es.resize(es0);
 }
'''
s=s[:start]+new+s[end:]
p.unlink();p.write_text(s)
e=P/'engine_aovl.cpp';s=e.read_text()+'''
extern "C" int hg_projection_stats(void*p,int64_t*out){if(!p||!out)return 0;for(int k=0;k<16;k++)out[k]=tlproject::stats[k];return 1;}
''';e.unlink();e.write_text(s)
