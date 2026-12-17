"""Generate exact incremental variants from the original C++ loop bodies.
No numeric expressions or policy definitions are replaced."""
from pathlib import Path
import subprocess
D=Path(__file__).resolve().parent;W=D.parents[1]/'runtime/triple_ledger_cumulative';O=D/'overrides';O.mkdir(exist_ok=True)
def body(path,fun,tail):
    s=path.read_text();i=s.index(fun);s=s[i:]
    j=s.index('for(size_t i=0;i<r.size();i++){')+len('for(size_t i=0;i<r.size();i++){')
    return s[j:s.index(tail,j)]
b6=body(W/'original_v6/replay.cpp','vector<Out> replay(', '}\n return out;')
s6=body(W/'v6_policy.cpp','vector<Out> stream(', '}return o;')
s7=body(W/'v7_policy.cpp','vector<Out> run(', '}return o;')
preamble=r'''
#include <cstring>
#include <memory>
#include <cstdlib>
#include <cstdio>
#include <limits>
static bool same_row(const Row&a,const Row&b){
 return a.dt==b.dt&&a.t==b.t&&a.f==b.f&&a.sel==b.sel&&a.base_side==b.base_side&&memcmp(a.g,b.g,sizeof(a.g))==0&&memcmp(a.p,b.p,sizeof(a.p))==0;
}
static bool stale(const Row&a,const Row&b,int64_t last){
 return a.t+32000<=last&&(a.valid!=b.valid||(a.valid&&(a.y[0]!=b.y[0]||a.y[1]!=b.y[1])));
}
template<class B> struct Lane{
 B state{};size_t j=0;int64_t slots[3]={-1,-1,-1};vector<Out> out;
};
static void emit(const Out&x,float*&out){*out++=x.side;*out++=x.score;*out++=x.actual;*out++=x.virt;}
'''
v6='''
#define aovl6_policy_received original_v6_policy_received
#define aovl6_policy_source_replay_received original_v6_policy_source_replay_received
#include "../runtime_placeholder"
#undef aovl6_policy_received
#undef aovl6_policy_source_replay_received
'''.replace('../runtime_placeholder',str(W/'v6_policy.cpp'))+preamble+'''
void basic_step(const vector<Row>&r,size_t i,const Policy&p,Book&book,size_t&j,int64_t*slots,vector<Out>&out){'''+b6+'''}
void learned_step(const vector<Row>&r,const vector<Feature>&f,size_t i,int mode,StreamBook&b,size_t&j,int64_t*slots,vector<Out>&o){'''+s6+'''}
struct Inc6{
 vector<Row>r;vector<Feature>f;size_t committed=0;array<Lane<Book>,9>basic;array<Lane<StreamBook>,7>learned;
 void reset(){committed=0;for(auto&l:basic)l=Lane<Book>{};for(auto&l:learned)l=Lane<StreamBook>{};}
 int eval(const Row*rows,const Feature*features,int n,float*out,bool state){
  if(n<=0||!rows||!features||!out)return 0;
  int m=aovl_source_month(rows[n-1].dt);if(aovl_source_month(rows[0].dt)!=m)return state?original_v6_policy_source_replay_received(rows,features,n,out):original_v6_policy_received(rows,features,n,out);
  size_t end=n-1;bool change=end<committed;
  if(!change&&committed)for(size_t i=0;i<committed;i++)if(!same_row(rows[i],r[i])||memcmp(features+i,&f[i],sizeof(Feature))!=0||(state&&stale(rows[i],r[i],r[committed-1].dt))){change=true;break;}
  if(change)reset();
  r.assign(rows,rows+n);f.assign(features,features+n);
  for(int k=0;k<9;k++){auto&l=basic[k];l.out.resize(n);for(size_t i=committed;i<end;i++)basic_step(r,i,policies[k],l.state,l.j,l.slots,l.out);
   auto b=l.state;auto j=l.j;int64_t slots[3];memcpy(slots,l.slots,sizeof(slots));basic_step(r,end,policies[k],b,j,slots,l.out);emit(l.out[end],out);}
  // Frozen coefficient path still consumes original basic labels; only StreamBook labels are masked in the original non-research path.
  if(!state)for(auto&v:r)v.valid=0;
  for(int k=0;k<7;k++){auto&l=learned[k];l.out.resize(n);for(size_t i=committed;i<end;i++)learned_step(r,f,i,k,l.state,l.j,l.slots,l.out);
   auto b=l.state;auto j=l.j;int64_t slots[3];memcpy(slots,l.slots,sizeof(slots));learned_step(r,f,end,k,b,j,slots,l.out);emit(l.out[end],out);}
  if(!state)for(int i=0;i<n;i++)r[i].valid=rows[i].valid;
  committed=end;return 1;
 }
};
static int inc6(const Row*r,const Feature*f,int n,float*out,bool state){
 static thread_local unique_ptr<Inc6> a,b;auto &x=state?a:b;
 try{if(!x)x=make_unique<Inc6>();int ok=x->eval(r,f,n,out,state);
 if(ok&&getenv("TL_V67_PARITY")){float ref[64];int v=state?original_v6_policy_source_replay_received(r,f,n,ref):original_v6_policy_received(r,f,n,ref);if(!v||memcmp(ref,out,sizeof(ref))){fprintf(stderr,"V6 parity mismatch n=%d\\n",n);return 0;}}
 return ok;}catch(...){x.reset();return state?original_v6_policy_source_replay_received(r,f,n,out):original_v6_policy_received(r,f,n,out);}
}
extern "C" int aovl6_policy_received(const Row*r,const Feature*f,int n,float*out){return inc6(r,f,n,out,false);}
extern "C" int aovl6_policy_source_replay_received(const Row*r,const Feature*f,int n,float*out){return inc6(r,f,n,out,true);}
'''
# Original basic replay uses labels even when streaming models are frozen: revisions matter in either mode.
v6=v6.replace('(state&&stale(rows[i],r[i],r[committed-1].dt))','stale(rows[i],r[i],r[committed-1].dt)')
v7='''
#define aovl7_policy_received original_v7_policy_received
#include "../runtime_placeholder"
#undef aovl7_policy_received
'''.replace('../runtime_placeholder',str(W/'v7_policy.cpp'))+preamble+'''
void step7(const vector<Row>&r,const vector<Heads>&h,const vector<Out>&parent,const vector<Out>&broad,size_t i,const Policy7&p,Memory&b,size_t&j,int64_t*slots,vector<Out>&o){'''+s7+'''}
struct Inc7{
 vector<Row>r;vector<Heads>h,g;vector<Out>p,b;size_t committed=0;array<Lane<Memory>,24>lanes;
 void reset(){committed=0;for(auto&l:lanes)l=Lane<Memory>{};}
 int eval(const Row*rows,const Heads*hh,const Heads*gg,const Out*pp,const Out*bb,int n,float*out){
  if(n<=0||!rows||!hh||!gg||!pp||!bb||!out)return 0;
  if(aovl_source_month(rows[0].dt)!=aovl_source_month(rows[n-1].dt))return original_v7_policy_received(rows,hh,gg,pp,bb,n,out);
  size_t end=n-1;bool change=end<committed;
  if(!change&&committed)for(size_t i=0;i<committed;i++)if(!same_row(rows[i],r[i])||stale(rows[i],r[i],r[committed-1].dt)||memcmp(hh+i,&h[i],sizeof(Heads))||memcmp(gg+i,&g[i],sizeof(Heads))||memcmp(pp+i,&p[i],sizeof(Out))||memcmp(bb+i,&b[i],sizeof(Out))){change=true;break;}
  if(change)reset();r.assign(rows,rows+n);h.assign(hh,hh+n);g.assign(gg,gg+n);p.assign(pp,pp+n);b.assign(bb,bb+n);
  for(int mode=0;mode<2;mode++)for(size_t k=0;k<pol.size();k++){auto&l=lanes[mode*pol.size()+k];auto&he=mode?g:h;auto&pa=mode?b:p;l.out.resize(n);
   for(size_t i=committed;i<end;i++)step7(r,he,pa,b,i,pol[k],l.state,l.j,l.slots,l.out);
   auto m=l.state;auto j=l.j;int64_t slots[3];memcpy(slots,l.slots,sizeof(slots));step7(r,he,pa,b,end,pol[k],m,j,slots,l.out);emit(l.out[end],out);}
  committed=end;return 1;
 }
};
extern "C" int aovl7_policy_received(const Row*r,const Heads*h,const Heads*g,const Out*p,const Out*b,int n,float*out){
 static thread_local unique_ptr<Inc7>x;try{if(!x)x=make_unique<Inc7>();int ok=x->eval(r,h,g,p,b,n,out);
 if(ok&&getenv("TL_V67_PARITY")){float ref[96];if(!original_v7_policy_received(r,h,g,p,b,n,ref)||memcmp(ref,out,sizeof(ref))){fprintf(stderr,"V7 parity mismatch n=%d\\n",n);return 0;}}return ok;
 }catch(...){x.reset();return original_v7_policy_received(r,h,g,p,b,n,out);}
}
'''
for k,s in [(6,v6),(7,v7)]:
    p=D/f'v{k}_stream_generated.cpp';p.write_text(s)
    subprocess.run(['g++','-O2','-fno-fast-math','-ffp-contract=off','-std=c++17','-shared','-fPIC','-Wl,-Bsymbolic',str(p),'-o',str(O/f'v{k}_policy.so')],check=True)
