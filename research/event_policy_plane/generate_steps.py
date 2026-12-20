"""Extract original equations into transaction-aware single-row native steps."""
from pathlib import Path
import sys
r=Path(sys.argv[1]);out=Path(sys.argv[2])
def slice_(s,a,b):return s[s.index(a):s.index(b,s.index(a))]
old=(r/'original_v6/replay.cpp').read_text();v6=(r/'v6_policy.cpp').read_text();v7=(r/'v7_policy.cpp').read_text();v8=(r/'v8_router.cpp').read_text();ex=(r/'v8_experts.cpp').read_text()
common=slice_(old,'struct Stat{','vector<Out> replay(')
# Every mutable cell is journaled only for provisional query evaluation.
def journal(s):
 return s.replace('void decay(int64_t t,double half){','void decay(int64_t t,double half){touch(*this);').replace('void decay(int64_t t,int64_t half){','void decay(int64_t t,int64_t half){touch(*this);').replace('void decay(int64_t t){','void decay(int64_t t){touch(*this);').replace('void update(const Feature&x,double grad,double step){','void update(const Feature&x,double grad,double step){touch(*this);')
def step(s,a,b,replace):
 x=slice_(s,a,b);return replace(x)
result=['''// Generated from original source formulas; no learned coefficients, thresholds or policies removed.
#pragma once
#include <array>
#include <vector>
#include <cstring>
#include <stdexcept>
#include <memory>
#include <deque>
#include <cmath>
#include <cstdint>
#include <algorithm>
namespace tl_event_policy {
using namespace std;
using Row=V6Row;using Out=V7Out;
struct Journal{struct Ref{void*p;size_t off,n;};vector<Ref> entries;vector<unsigned char> bytes;
 template<class T>void save(T&v){static_assert(is_trivially_copyable_v<T>);size_t n=bytes.size();entries.push_back({&v,n,sizeof(T)});bytes.resize(n+sizeof(T));memcpy(bytes.data()+n,&v,sizeof(T));}
 void restore(){for(auto i=entries.rbegin();i!=entries.rend();++i)memcpy(i->p,bytes.data()+i->off,i->n);entries.clear();bytes.clear();}
};
inline thread_local Journal*active=nullptr;
template<class T>inline void touch(T&v){if(active)active->save(v);}
constexpr int NG=263,MAX=9;
''']
# original code includes template load and other irrelevant functions; keep only original policies/arithmetic.
common=common.replace(slice_(common,'template<class T> vector<T> load','double val('),'')
result.append(journal(common))
result.append('inline Out fixed_step(Book&book,int64_t(&slots)[3],const Row&z,const Policy&p){touch(slots);'+slice_(old,'double d=2*z.p[0]','out[i]={selected?s:-1,float(d),float(a),float(v)};')+'return {selected?s:-1,float(d),float(a),float(v)};}')
result.append(journal(slice_(v6,'constexpr int NF=54','vector<Out> stream(')))
code=slice_(v6,'auto p0=actualPred(b,z,f[i],0)','o[i]={sel?side:-1,float(d),float(a),float(v)};').replace('f[i]','f')
result.append('inline Out stream_step(StreamBook&b,int64_t(&slots)[3],const Row&z,const Feature&f,int mode){touch(slots);'+code+'return {sel?side:-1,float(d),float(a),float(v)};}')
result.append('namespace seven {')
result.append(journal(slice_(v7,'constexpr int K=14','vector<Out> run(')))
code=slice_(v7,'int ps=parent[i].side','o[i]={sel?side:-1,float(d),float(a),float(v)};').replace('parent[i]','parent').replace('broad[i]','broad')
result.append('inline Out policy_step(Memory&b,int64_t(&slots)[3],const Row&z,const Heads&f,const Out&parent,const Out&broad,const Policy7&p){touch(slots);'+code+'return {sel?side:-1,float(d),float(a),float(v)};}\n}')
# Reuse V8 router and expert correction equations. Historical pending records
# are supplied by the shared source queue, rather than copied into each policy.
result.append('namespace eight {')
v8struct=journal(slice_(v8,'struct Pred{','struct Event{'))
result.append(v8struct)
route=slice_(v8,'struct Engine{','struct Policy8{')
query=slice_(route,' double query(', '\n};')
result.append('struct Engine{array<array<State,263>,2> book{};void learn(const Row&r,int s,int64_t t){if(!r.valid)return;int best=r.y[1]>r.y[0];for(int h=0;h<2;h++)for(int g:r.g){auto&b=book[h][g];b.decay(t,h?21600000.:1800000.);b.n[s]++;b.win[s]+=r.y[s]>0;b.cash[s]+=utility(r.y[s]);if(r.y[best]>0&&r.y[0]!=r.y[1]){b.vn++;b.vs+=best?1.:-1.;}}}'+query+'};')
code=slice_(v8,'int s=b[i].side;','o[i]={side,float(score),float(dual),0};').replace('b[i]','base').replace('p[i]','pred').replace('policy.kind','kind')
result.append('inline Out route_step(Engine&mem,const Row&z,const Pred&pred,const Out&base,int m,int kind){if(base.side<0)return {-1,0,0,0};'+code+'return {side,float(score),float(dual),0};}')
result.append(journal(slice_(ex,'constexpr int E=9, G=320;','struct Experts{').replace('struct Pred{float p[12];};','')))
expert=slice_(ex,'struct Experts{','\n};')
vote=slice_(expert,' double vote(', '\n') if '\n' in expert[expert.index(' double vote(')+1:] else expert[expert.index(' double vote('):]
# original advance loop body, converted to direct maturity callback
learn=slice_(expert,'if(!a.valid)continue;','\n double vote(').replace('if(!a.valid)continue;','if(!a.valid)return;')
# original suffix closes two update loops + while + method; drop while closure
assert learn.endswith('}}}}}'),learn[-20:]
learn=learn[:-1]
result.append('struct Experts{array<array<Stats,G>,2> b{};void learn(Feedback a,int64_t t){'+learn+vote+'};')
code=slice_(ex,'int s=base[0][i].side;','result[i]={side,float(v),0,0};').replace('base[0][i]','base[0]').replace('base[k][i]','base[k]').replace('p[i]','pred').replace('x[i]','geo_input').replace('if(s<0)continue;','if(s<0)return {-1,0,0,0};')
result.append('inline Out expert_step(Experts&mem,const Row&z,const Pred&pred,const Feature&geo_input,const Out*base,int m,int variant,Feedback&fdb){'+code+'fdb={z.t,z.valid,{z.y[0],z.y[1]},side,ctx,adv};return {side,float(v),0,0};}\n}')
result.append((Path(__file__).parent/'plane_body.hpp').read_text())
out.write_text('\n'.join(result))
