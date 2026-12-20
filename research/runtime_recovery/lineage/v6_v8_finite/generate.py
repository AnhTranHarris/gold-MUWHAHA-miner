"""Generate finite V6–V8 source-plane from authenticated parent equations."""
from pathlib import Path
import sys
P=Path(__file__).resolve().parent
src=Path(sys.argv[1]);out=Path(sys.argv[2])
s=src.read_text()
def rep(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError(f'anchor {s.count(a)}: {a[:100]}')
 s=s.replace(a,b)
# Preserve all query arithmetic and policy thresholds. Eliminate old learners
# (including recursive Head update) from the compiled policy plane.
def remove_function(a):
 global s
 i=s.index(a);j=s.index('{',i);depth=1;k=j+1
 while depth:
  if s[k]=='{':depth+=1
  if s[k]=='}':depth-=1
  k+=1
 s=s[:i]+s[k:]
for a in ('void learn(Book&','void update(StreamBook&','void learn(Memory&','void learn(const Row&r,int s,int64_t t)','void learn(Feedback a,int64_t t)'):
 remove_function(a)
a=s.index('struct Head{');b=s.index('struct Expert{',a)
s=s[:a]+'''struct Head{array<double,NF+1>w{},v{},sum{};uint32_t live=0;
 double eval(const Feature&x)const{double z=w[0];for(int k=0;k<NF;k++)z+=w[k+1]*x.x[k];return clamp(z,-2.,2.);}
};
'''+s[b:]
for k in ('Stat','Expert','SideAuthority','Stat2','State','Stats'):
 rep('struct '+k+'{','struct '+k+'{uint32_t live=0;')
# Repeated read-only measurements at the same timestamp must not repeatedly
# journal and multiply identical cells. Writes still journal explicitly.
import re
s=re.sub(r'([xbzae])\.decay\((r\.dt|t)(,[^;]*)?\);',lambda m:f'if({m[1]}.last!={m[2]}){m[0]}',s)
# Pure expert advice construction separated from adaptive vote. On commit,
# consume the already-issued expert side, not a recalculated verdict.
a=s.index('inline Out expert_step(');b=s.index('\n}',a)
old=s[a:b]
i=old.index('int s=base[0].side');j=old.index('double v=mem.vote')
pre=old[i:j].replace('if(s<0)return {-1,0,0,0};','if(s<0)return Feedback{};')
pre=pre.replace('return Feedback{};','return Feedback{z.t,0,{0,0},-1,{},{}};')
s=s[:a]+'''inline Feedback expert_advice(const Row&z,const Pred&pred,const Feature&geo_input,const Out*base,int m){'''+pre+'''return {z.t,z.valid,{z.y[0],z.y[1]},s,ctx,adv};}
inline Out expert_step(Experts&mem,const Row&z,const Pred&pred,const Feature&geo_input,const Out*base,int m,int variant,Feedback&fdb){
 auto f=expert_advice(z,pred,geo_input,base,m);if(f.side<0)return {-1,0,0,0};
 double v=mem.vote(z.dt,f.ctx,f.advice,variant==1);int side=abs(v)>(variant?.12:.24)?v>0:f.side;
 f.side=side;fdb=f;return {side,float(v),0,0};}
'''+s[b:]
rep('size_t id=0;','size_t id=0;int decision=-1;array<int8_t,16> issued6{};array<int8_t,24> issued7{},issued8{};')
rep('Input x;array<int8_t,16> s6{};', 'Row row{};Feature f{};seven::Heads h[2]{};size_t id=0;array<int8_t,16> s6{};')
# Month-specific frozen selection is still authorized externally. Adaptive
# state itself must not reset just because the calendar changes.
rep('struct Plane {', (P/'impulse.hpp').read_text()+'\nstruct Plane {')
rep('unique_ptr<Month> month[2];','unique_ptr<Month> month=make_unique<Month>(0);')
rep('vector<Pending> queue;size_t head=0,cursor=0,preview_size=0;', '''deque<Pending> queue;size_t head=0,cursor=0,preview_size=0;
 deque<EvidencePacket> impulses;size_t expired_head=0,preview_impulses=0;
 uint64_t added=0,expired=0,stale=0,peak_impulses=0,issued_commits=0,preview_commits=0,late=0;''')
a=s.index(' Month& bank(');b=s.index('\n void base_select',a)
s=s[:a]+' Month& bank(int64_t){return *month;}'+s[b:]
rep('int mo=m.id%12+1;','int mo=aovl_source_month(x.row.dt)%12+1;')
a=s.index(' template<class Label>void mature(');b=s.index(' template<class Probes',a)
s=s[:a]+(P/'plane_methods.hpp').read_text()+s[b:]
rep('if(lastfill>d){rewinds++;return false;}','if(lastfill>d||d<frontier-1){rewinds++;throw logic_error("V6-V8 forbidden historical query");}')
rep('if(head>=64){queue.erase(queue.begin(),queue.begin()+head);head=0;}','''while(head){queue.pop_front();--head;}
  while(expired_head){impulses.pop_front();--expired_head;}''')
rep('preview_size=queue.size();preview=true;', 'preview_size=queue.size();preview_impulses=impulses.size();preview=true;')
rep('mature(t,label);frontier=d;', 'mature(t,d,label);frontier=max(frontier,d);')
rep('journal.restore();queue.resize(preview_size);','journal.restore();queue.resize(preview_size);impulses.resize(preview_impulses);')
a=s.index(' Plane(const Plane&o)');b=s.index(' ~Plane()',a)
s=s[:a]+''' Plane(const Plane&o):month(make_unique<Month>(*o.month)),queue(o.queue),head(o.head),cursor(o.cursor),preview_size(o.preview_size),impulses(o.impulses),expired_head(o.expired_head),preview_impulses(o.preview_impulses),added(o.added),expired(o.expired),stale(o.stale),peak_impulses(o.peak_impulses),issued_commits(o.issued_commits),preview_commits(o.preview_commits),late(o.late),lastfill(o.lastfill),frontier(o.frontier),commits(o.commits),previews(o.previews),matures(o.matures),rewinds(o.rewinds),maxpending(o.maxpending){
 if(o.preview)throw runtime_error("cannot clone provisional source transaction");
 memcpy(e8,o.e8,sizeof(e8));memcpy(x8,o.x8,sizeof(x8));
 }
''' + s[b:]
# Original includes are stripped by parent generator because this header is
# included within hgaovl after layouts and standard headers.
s='\n'.join(l for l in s.splitlines() if not l.startswith('#include '))+'\n'
out.write_text(s)
