"""Additive state surfaces for independent AOVL clocks and active contracts.
Retain callback bindings and immutable/archived payload storage in their owner.
No decision, feature, maturity or routing expression is changed.
"""
from pathlib import Path
import re,sys
root=Path(sys.argv[1])
def edit(name,fn):
 p=root/name;s=fn(p.read_text())
 if p.is_symlink():p.unlink()
 p.write_text(s)
def insert(s,pattern,code):
 m=list(re.finditer(pattern,s))
 if len(m)!=1:raise RuntimeError((pattern,len(m)))
 i=m[0].end();return s[:i]+code+s[i:]
def codec(s,typ,names,apply=False):
 fields=names.split()
 method=' template<class A> void wu27_state(A&_wire){_wire('+','.join(fields)+');}'
 if apply:method+=' void wu29_apply('+typ+'&&source_state){'+''.join(f'{x}=std::move(source_state.{x});' for x in fields)+'}'
 # C arrays require element-level copy rather than assignment.
 if apply:
  for x in {'dc','l','v','eb','ea','last','vol','oldrec','oldflow','arm','alpha'} & set(fields):
   method=method.replace(f'{x}=std::move(source_state.{x});',f'std::memcpy(&{x},&source_state.{x},sizeof({x}));')
 return insert(s,r'\bstruct '+typ+r'\s*\{',method)
rec={
12:'decision fill teacher group month dt t x parent final label targets',
13:'d f teacher neighbor pop mask m dt t x p o y near targets',
14:'d f teacher shadow pop mask m dt t x p o y targets',
15:'d f teacher counter pop mask old m dt t x p o y targets',
16:'d f teacher counter m dt t mask p x o y targets',
17:'d f teacher counter pop mask m dt t p x o y tg',
18:'d f m pop mask mature x o y g p',
19:'origin d f k m pop mask eligible mature p x offer admit priority y',
20:'origin d f k m pop mask eligible mature p x offer admit priority y',
21:'origin d f k m pop mask eligible mature p x offer admit priority y'}
types={
12:[('DC','dir anchor ex prev start ext prior',False),('Clock','dc month ordinal',True)],
13:[('W','n lo hi',False),('Clock','w eb ea vol spr last oldrec oldflow arm month',True)],
14:[('Leg','top low conf scale depth start ext stage init',False),('Clock','l v eb ea spr alpha last since month',True)],
19:[('Bar','span bucket o h l c prev ph pl pt up dn mpos mneg pdm ndm tr adx force vol ma n done',False),('Flow','a db da ab aa bs as sg dt sp cr',False),('Anchor','d pop mask p done',False)],
20:[('MarkTable','a n',False),('Hazard','global coarse fast slow last prev key ready sp dt vol bt at run surprise bdir adir aux flow',False),('Stat','n total duration',False),('Trial','maturity c f y duration',False),('Horizon','global coarse fine q learned firstB firstS none expired',False),('LiveTrial','origin record c f y duration gap',False)],
21:[('Stat','count b a n tot',False),('Clock','global ctx oldctx db da dt gap sp flow activity posterior f s v w g state',True)]}
# Fields that actually change inference/admission, not immutable models or callbacks.
fields={
12:'clock pending received',
13:'clock pending received month',
14:'clock pending received month',
15:'pending received month',
16:'start pending received month',
17:'w start pending received month',
18:'start pending received month',
19:'bar flow start received month wait pending slots selected',
20:'sg ab sp_sum hz h live month start received processed settled slots selected',
21:'clock month received processed settled slots selected'}
views={12:'clock.q',13:'clock.q',14:'clock.q',15:'qmonth',16:'qmonth',17:'qmonth',18:'qmonth',19:'qmonth',20:'qmonth',21:'monthq'}
def stage(n,s):
 for typ,names,ap in types.get(n,[]):s=codec(s,typ,names,ap)
 s=codec(s,'Record',rec[n])
 f=fields[n].split(); rows='records' if n==12 else 'rows'
 # For the last two stages pending row identities come from the V19 maturity
 # frontier; V21 maps the same prior id onto its own independent row index.
 ids='pending' if n<=19 else ('prior' if n==20 else 'wu29_indices(prior)')
 idxmethod=''
 if n==19:idxmethod=' const std::set<int>& wu29_pending()const{return pending;}'
 if n==21:idxmethod=' std::set<int> wu29_indices(const std::set<int>& prior)const{std::set<int> out;for(int i:prior){auto k=record_by_prior.find(i);if(k!=record_by_prior.end())out.insert(k->second);}return out;}'
 witness=['uint64_t total=0,quote_count=0,own_count=0,input_count=0,extra_count=0,extra2_count=0;','bool bound=false;','std::vector<std::pair<int,Record>> active;']
 # Historical input/index storage stays live and its size is checked; no quote
 # vectors or matured rows are serialized/reconstructed at this boundary.
 own='own.size()' if n>=13 else '0'; inp='inputs.size()' if 13<=n<=18 else '0'
 ex='gaps.size()' if n==19 else ('record_by_prior.size()' if n==21 else '0')
 ex2='record_by_origin.size()' if n==21 else '0'
 copied=''.join(f' std::decay_t<decltype(Connection::{x})> {x};' for x in f)
 init=','.join(f'{x}(c.{x})' for x in f)
 # Hold clocks contain quote view references, deliberately not exported.
 col='x' if n<=18 else 'i'
 cap=f''' s.total={rows}.size();s.quote_count={views[n]}.size();s.own_count={own};s.input_count={inp};s.extra_count={ex};s.extra2_count={ex2};s.bound=enabled();for(int i:{ids})s.active.emplace_back(i,{rows}.at(i));'''
 matches=f'''s.total=={rows}.size()&&s.quote_count=={views[n]}.size()&&s.own_count=={own}&&s.input_count=={inp}&&s.extra_count=={ex}&&s.extra2_count=={ex2}&&s.bound==enabled()&&s.received==received'''
 if n<=19:matches+='&&s.pending==pending'
 args='const std::set<int>& prior' if n>=20 else ''
 arg2=', '+args if args else ''
 apply=''.join(f'{x}.wu29_apply(std::move(s.{x}));' if x=='clock' else f'{x}=std::move(s.{x});' for x in f)
 block=f'''
public:
 {idxmethod}
 struct WU29State {{
 {''.join(witness)}{copied}
 explicit WU29State(const Connection&c):{init}{{}}
 template<class A> void wu27_state(A&a){{a(total,quote_count,own_count,input_count,extra_count,extra2_count,bound,active,{','.join(f)});int k=-1;for(auto&v:active){{if(v.first<=k)throw std::runtime_error("V{n} pending order");k=v.first;}}}}
 }};
 WU29State wu29_capture({args})const{{WU29State s(*this);{cap}return s;}}
 bool wu29_matches(const WU29State&s{arg2})const{{if(!({matches}))return false;auto&active=s.active;auto keyset={ids};if(keyset.size()!=active.size())return false;auto j=keyset.begin();for(auto&v:active)if(*j++!=v.first)return false;return true;}}
 void wu29_restore(WU29State&&s){{for(auto&v:s.active){rows}.at(v.first)=std::move(v.second);{apply}}}
'''
 # Existing public prefix is unambiguous immediately after Connection private members.
 k=s.index('class Connection'); i=s.index('public:',k)
 return s[:i]+block+s[i:]
for n in range(12,22):edit(f'v{n}_received.hpp',lambda s,n=n:stage(n,s))
edit('v17_regime_received.hpp',lambda s:codec(s,'W','ms l bl bh al ah rv tv spread up down'))
edit('tl_received_view.hpp',lambda s:insert(s,r'template<size_t Capacity> class Prefix\s*\{','\npublic: template<class A>void wu27_state(A&a){a(values,n);}\nprivate:'))
# Outer active legacy-event scheduling state. Disk-backed finished inference
# matrices and callback bindings are not copied; this is matching-frontier recovery.
def outer(s):
 names=('v21_published v21_matured v20_published v20_matured v19_published v19_matured v18_published v18_matured v17_published v17_matured v16_published v16_matured v16_v4_slots v16_v4_month v15_published v15_matured v14_published v14_matured v13_published v13_matured v11_event_pending v11_event_publish_ready v11_published v10_pending_frames v9_pending_frames v8_frames v8_probes v6_pending_frames transition_frames transition_probes probe_pending bucket last_event event_mid').split()
 stages=list(range(12,22))
 decl=''.join(f' std::decay_t<decltype(Connection::{x})> {x};' for x in names)+''.join(f' hgaovl{n}::Connection::WU29State v{n};' for n in stages)
 init=','.join([f'{x}(c.{x})' for x in names]+[f'v{n}(c.v{n}.wu29_capture('+('c.v19.wu29_pending()' if n>=20 else '')+'))' for n in stages])
 ar=','.join(names+[f'v{n}' for n in stages])
 check='&&'.join(f'v{n}.wu29_matches(s.v{n}'+(',s.v19.pending' if n>=20 else '')+')' for n in stages)
 mov=''.join(f'{x}=std::move(s.{x});' for x in names)+''.join(f'v{n}.wu29_restore(std::move(s.v{n}));' for n in stages)
 b=f'''
 struct WU29State{{uint64_t frames_count=0,probes_count=0,events_count=0;int64_t received_frontier=-1;{decl}
 explicit WU29State(const Connection&c):{init}{{frames_count=c.frames.size();probes_count=c.probes.size();events_count=c.v11_events.size();received_frontier=c.received;}}
 template<class A>void wu27_state(A&a){{a(frames_count,probes_count,events_count,received_frontier,{ar});}}
 }};
 WU29State wu29_capture()const{{return WU29State(*this);}}
 bool wu29_matches(const WU29State&s)const{{return s.frames_count==frames.size()&&s.probes_count==probes.size()&&s.events_count==v11_events.size()&&s.received_frontier==received&&{check};}}
 void wu29_restore(WU29State&&s){{{mov}}}
'''
 # WU27 adds a public recovery surface at an anchored insertion point.
 return insert(s,r'(?= struct WU27Rolling \{)',b)
edit('aovl_native.hpp',outer)
