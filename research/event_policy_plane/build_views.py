"""Compile a family of original source sensors against the same received-prefix
view. No full-market tape copy or origin shift. V10 continuity is incremental."""
from pathlib import Path
import re,sys,subprocess
R=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True)
for name in ('v6_geometry','v7_geometry','v8_scan','v9_scan','v10_scan','v11_scan'):
 s=(R/(name+'.cpp')).read_text()
 for inc in ('original_v6/decision.cpp','v8_scan_original.cpp'):
  s=s.replace(f'#include "{inc}"',(R/inc).read_text())
 # define the view after the Q layout, before any original scanner
 a=re.search(r'struct Q\s*\{[^}]*\};',s);assert a,name
 s=s[:a.end()]+'\n#include "source_quote_view.hpp"\n'+s[a.end():]
 s=re.sub(r'const vector<Q>\s*&',r'const SourceQuoteView&',s)
 s=s.replace('vector<Q>v(q,q+n)','SourceQuoteView v(q,n)')
 if name=='v10_scan':
  a=s.index('static void continuity10(');b=s.index('\nextern "C"',a)
  s=s[:a]+'''// One rolling cumulative continuity stream, shared by all five windows.
#include <deque>
struct ContinuityState {std::deque<Pref> p{Pref{}};int base=0,done=0;int64_t first=0;
 const Pref& at(int i)const{if(i<base||i>done)throw runtime_error("continuity frontier");return p[i-base];}
 void receive(const SourceQuoteView&q,int d){if(done==0)first=q[0].t;if(q[0].t!=first)throw runtime_error("continuity tape changed");
  for(int j=done;j<=d;j++){Pref z=p.back();z.spread+=q[j].a-q[j].b;if(j){auto dt=q[j].t-q[j-1].t;z.a+=dt>250;z.b+=dt>1000;z.c+=dt>2000;z.gap+=max(int64_t(0),dt-250);if(dt>2000)z.last=j;}p.push_back(z);done=j+1;}
  int safe=max(0,d-2);int l=lower_bound(q.begin(),q.begin()+safe+1,q[safe].t-300000,[](const Q&v,int64_t t){return v.t<t;})-q.begin();while(base<l){p.pop_front();base++;}
 }
};
static ContinuityState continuity_state;
static void continuity10(const SourceQuoteView&q,int d,float*out){auto&s=continuity_state;s.receive(q,d);array<float,34>x{};int k=0;for(int h:{1000,5000,30000,120000,300000}){int l=lower_bound(q.begin(),q.begin()+d+1,q[d].t-h,[](const Q&v,int64_t t){return v.t<t;})-q.begin();auto&a=s.at(d+1);auto&b=s.at(l+1);double n=max(1,d-l);x[k++]=log1p(d-l)/10.;x[k++]=double(a.a-b.a)/n;x[k++]=double(a.b-b.b)/n;x[k++]=double(a.c-b.c)/n;x[k++]=log1p(double(a.gap-b.gap)/h);x[k++]=log1p(double(a.spread-s.at(l).spread)/(d-l+1))/5.;}auto last=s.at(d+1).last;x[k++]=last<0?1.:min(1.,log1p(double(q[d].t-q[last].t))/16.);x[k++]=log1p(d?double(q[d].t-q[d-1].t):0.)/12.;double ph=2*acos(-1.)*(q[d].t%86400000)/86400000.;x[k++]=sin(ph);x[k++]=cos(ph);copy(x.begin(),x.end(),out);}
''' +s[b:]
 s=s.replace('extern "C" int aovl','extern "C" __attribute__((visibility("default"))) int aovl')
 target=out/(name+'.cpp');target.write_text(s)
 subprocess.run(['g++','-O3','-ffp-contract=off','-std=c++17','-shared','-fPIC','-Wl,-Bsymbolic','-fvisibility=hidden','-fvisibility-inlines-hidden','-I'+str(R),'-I'+str(Path(__file__).resolve().parent.parent/'shared_source_plane'),str(target),'-o',str(R/(name+'_view.so'))],check=True)
