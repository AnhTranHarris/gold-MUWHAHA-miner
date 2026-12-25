from pathlib import Path
import sys
s=Path(sys.argv[1]);o=Path(sys.argv[2])
parts=['#include <bits/stdc++.h>\nstruct Q{int64_t t;int32_t b,a;};\n#include "source_month.hpp"\n#include "source_quote_view.hpp"\n#include "rolling_market.hpp"\n']
parts.append((o/'rolling_market.hpp').read_text().replace('#pragma once','').replace('namespace tl_continuity','namespace tl_old_continuity'))
for p,ns in ((o,'old'),(s,'new')):
 for k,end in [(12,'struct Grade'),(13,'using StaticFn'),(14,'constexpr int WIDTH')]:
  x=(p/f'v{k}_received.hpp').read_text()
  start=x.index('namespace hgaovl')
  x=x[start:x.index(end,start)]+ '}\n'
  x=x.replace(f'hgaovl{k}',f'{ns}{k}')
  if ns=='old':x=x.replace('tl_continuity::','tl_old_continuity::')
  parts.append(x)
parts.append(r'''
int main(){
 std::mt19937_64 rng(1832);std::vector<Q> q;q.reserve(110000);
 old12::Clock a;new12::Clock b;old13::Clock c;new13::Clock d;old14::Clock e;new14::Clock f;
 tl_old_continuity::EMA<3> old;tl_continuity::EMA<3> now;
 int px=280000;int64_t t=1788220800000LL;old.seed(t,{1,2,3});now.seed(t,{1,2,3});
 for(int i=0;i<105000;i++){
  int64_t gap=i%17000==16000?3660000:i%16000==15999?2678400000LL:i%1111==0?15000:rng()%570;
  t+=gap;px+=int(rng()%15)-7;int sp=5+rng()%70;
  q.push_back({t,px,px+sp});
  a.observe(q.data(),i);b.observe(q.data(),i);float ax[160],bx[160];a.read(ax);b.read(bx);
  if(memcmp(ax,bx,sizeof(ax))){std::cerr<<"V12 "<<i<<"\n";return 1;}
  bool parent=i%5==0;float cx[52]{},dx[52]{},ex[72]{},fx[72]{};
  int cm=c.observe(q.data(),i,parent,cx),dm=d.observe(q.data(),i,parent,dx),em=e.observe(q.data(),i,parent,ex),fm=f.observe(q.data(),i,parent,fx);
  if(cm!=dm||em!=fm||memcmp(cx,dx,sizeof(cx))||memcmp(ex,fx,sizeof(ex))){std::cerr<<"V13/V14 "<<i<<"\n";return 2;}
  std::array<double,3> x{double(rng()%200),double(rng()%300)-150,double(rng()%1000)};
  if(i%97==0){old.expire(t,.02);now.expire(t,.02);}else{old.add(t,.02,x);now.add(t,.02,x);}
  if(memcmp(old.sum.data(),now.sum.data(),sizeof(x))||memcmp(&old.weight,&now.weight,sizeof(double))||old.seq!=now.seq){std::cerr<<"EMA "<<i;return 3;}
 }
 tl_rolling_slots::Fixed<std::array<int64_t,3>,1025> ring;
 std::deque<std::array<int64_t,3>> reference;
 for(size_t i=0;i<105000;i++){
  std::array<int64_t,3> x{int64_t(rng()),int64_t(rng()),int64_t(rng())};
  ring.push_back(x);reference.push_back(x);if(reference.size()>1025)reference.pop_front();
  for(int j=0;j<4;j++){auto k=rng()%reference.size();if(ring[i+1-reference.size()+k]!=reference[k])return 4;}
  if(i>=1025){try{ring[i-1025];return 5;}catch(const std::out_of_range&){}}
 }
 std::cout<<"PASS: 105,000 exact V12/V13/V14 received transitions and finite EMA recurrences; 105,000 fixed-slot prefix updates under wrap and expiry\n";
}
''')
Path('rebuild/storage_unit.cpp').write_text('\n'.join(parts))
