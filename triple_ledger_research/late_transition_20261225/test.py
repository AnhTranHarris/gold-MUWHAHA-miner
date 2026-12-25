from pathlib import Path
import sys
s=Path(sys.argv[1]);o=Path(sys.argv[2])
parts=['#include <bits/stdc++.h>\nstruct Q{int64_t t;int32_t b,a;};\n#include "source_month.hpp"\n#include "source_quote_view.hpp"\n#include "rolling_market.hpp"\n#include "late_transition.hpp"\n#include "late_admission.hpp"\n']
for p,ns in ((o,'old'),(s,'new')):
 for k,end in [(12,'struct Grade'),(13,'using StaticFn'),(14,'constexpr int WIDTH')]:
  x=(p/f'v{k}_received.hpp').read_text()
  start=x.index('namespace hgaovl')
  x=x[start:x.index(end,start)]+ '}\n'
  x=x.replace(f'hgaovl{k}',f'{ns}{k}')
  parts.append(x)
parts.append(r'''
int main(){
 std::mt19937_64 rng(92423);
 std::vector<Q> q; q.reserve(100000);
 old12::Clock a;new12::Clock b;old13::Clock c;new13::Clock d;old14::Clock e;new14::Clock f;tl_late_transition::Market owner;
 int px=280000;int64_t t=1788220800000LL;
 for(int i=0;i<85000;i++){
  int gap=i%17000==16000?3660000:i%16000==15999?2678400000LL:i%1111==0?15000:rng()%570;
  // Month boundaries and long clock gaps, with independent bid and ask changes.
  t+=gap;px+=int(rng()%15)-7;int sp=5+rng()%70;
  q.push_back({t,px,px+sp});
  a.observe(q.data(),i);b.observe(q.data(),i);owner.receive(q.data(),i);
  float ax[160],bx[160];a.read(ax);b.read(bx);
  if(memcmp(ax,bx,sizeof(ax))){for(int j=0;j<160;j++)if(memcmp(ax+j,bx+j,4))std::cerr<<"V12 "<<i<<" "<<j<<" "<<std::hexfloat<<ax[j]<<" "<<bx[j]<<std::endl;return 1;}
  bool parent=i%5==0;float cx[52]{},dx[52]{},ex[72]{},fx[72]{};
  int cm=c.observe(q.data(),i,parent,cx),dm=d.observe(owner,parent,dx);
  int em=e.observe(q.data(),i,parent,ex),fm=f.observe(owner,parent,fx);
  if(cm!=dm||em!=fm||memcmp(cx,dx,sizeof(cx))||memcmp(ex,fx,sizeof(ex))){std::cerr<<"V13/V14 mismatch "<<i<<" "<<cm<<" "<<dm<<" "<<em<<" "<<fm<<std::endl;return 2;}
 }
 std::cout<<"PASS: 85,000 V12 mirrored transitions and 85,000 paired V13/V14 source-market transitions, every emitted feature byte identical, dense quotes, independent spread, gaps, finite expiry and source rollover\n";
 struct Row{int origin=0;bool eligible=false;std::array<int,48>offer{},admit{};std::array<float,48>priority{};};
 tl_late_transition::Admission<48> admission;admission.reset();std::array<std::array<int64_t,3>,48> slots;for(auto&s:slots)s.fill(-1);std::array<std::set<int>,48>selected;
 int64_t time=0;std::vector<Q> tape; tape.reserve(50000);
 for(int i=0;i<30000;i++){
  time+=rng()%2600;tape.push_back({time,0,0});std::vector<Row> rows(rng()%8);for(auto&r:rows){r.origin=std::max(0,i-int(rng()%20));r.eligible=rng()%3;for(int j=0;j<48;j++){r.offer[j]=int(rng()%4)-2;r.admit[j]=r.offer[j]==-2?-2:-1;r.priority[j]=int(rng()%7)-3;}}
  auto ref=rows;
  for(int j=0;j<48;j++){auto&s=slots[j];auto it=std::min_element(s.begin(),s.end());if(*it>=time)continue;int best=-1;float val=-std::numeric_limits<float>::infinity();for(int k=0;k<int(ref.size());k++){auto&r=ref[k];if(r.eligible&&r.offer[j]>=0&&!selected[j].count(r.origin)&&r.priority[j]>val){best=k;val=r.priority[j];}}if(best>=0){auto&r=ref[best];r.admit[j]=r.offer[j];selected[j].insert(r.origin);*it=time+31000;}}
  admission.admit(rows,0,time,time+1000);for(size_t k=0;k<rows.size();k++)if(rows[k].admit!=ref[k].admit){std::cerr<<"admission "<<i;return 3;}
  if(admission.slots!=slots)return 4;
  if(time>=admission.next_prune)for(auto&s:selected)while(!s.empty()&&time-tape[*s.begin()].t>120000)s.erase(s.begin());
  admission.prune(tape.data(),time);for(int j=0;j<48;j++){for(auto x:selected[j])if(!(admission.selected.at(x)&(1ULL<<j)))return 5;}size_t count=0;for(auto&s:selected)count+=s.size();if(count!=admission.identities())return 6;
 }
 std::cout<<"PASS: 30,000 admission batches, all 48 authorities, independent slots, ties, duplicate origins and expiration\n";
}
'''.replace('int gap=i%17000','int64_t gap=i%17000'))
Path('rebuild/clock_unit.cpp').write_text('\n'.join(parts))
