#define main prior_cli
#include "../reciprocal/directional.cpp"
#undef main
#include "range_books.hpp"
int main(int argc,char**argv){try{
 Tape t(argv[1]);size_t offset=stoull(argv[2]),n=stoull(argv[3]);if(offset+n>t.n)throw runtime_error("bounds");const Q*q=t.q+offset;
 Market m;R123Geometry h;DirectionBooks old;SharedDirection neo;Recip links;FastVirtual vf(q);size_t offers=0;
 for(size_t i=0;i<n;i++){
  links.expire(q[i].t);old.advance(q[i]);vf.advance(i,links,&neo);
  if(old.published!=neo.state.published||old.mature.size()!=neo.state.mature.size())throw runtime_error("maturity position");
  for(int g=0;g<6;g++){if(old.n[g]!=neo.state.n[g])throw runtime_error("rolling count");for(int s=0;s<2;s++)if(old.profit(g,s)!=neo.profit(g,s)||old.loss(g,s)!=neo.state.loss(g,s))throw runtime_error("parent feedback");}
  m.advance(q[i]);h.advance(q[i]);if(m.events||h.mask){int g=sourceGroup(m.events,h.mask);double a=double(i%81)/12,b=double(i%77)/13;old.add(q[i].t,g,a,b);vf.add(i,q[i].t,int(i%4),Pub{},g,a,b);++offers;}
  if(!links.active.empty()&&links.active.front().issued<q[i].t-TTL)throw runtime_error("expired evidence");
 }
 cout<<"{\"quotes\":"<<n<<",\"offers\":"<<offers<<",\"parent_mature\":"<<old.published<<",\"exact_feedback_checks\":"<<n*12*2<<",\"rolling_parity\":true}\n";
 }catch(exception&e){cerr<<e.what()<<"\n";return 1;}}
