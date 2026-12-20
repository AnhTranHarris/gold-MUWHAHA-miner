#define main directional_reference_cli
#include "../reciprocal/directional.cpp"
#undef main
#include "range_books.hpp"
#include "reference_virtual.hpp"
static void equal(const Recip&a,const Recip&b){
 for(int r=0;r<3;r++){
  if(a.maturity[r]!=b.maturity[r])throw runtime_error("maturity");
  for(int s=0;s<3;s++)if(a.delivered[r][s]!=b.delivered[r][s])throw runtime_error("delivery");
 }
 if(a.active.size()!=b.active.size()||a.expired!=b.expired)throw runtime_error("window parity");
 for(size_t i=0;i<a.active.size();i++){
  const auto&x=a.active[i];const auto&y=b.active[i];
  if(x.issued!=y.issued||x.grp!=y.grp||memcmp(&x.target,&y.target,sizeof(Pub)))throw runtime_error("event labels");
 }
 for(int r=0;r<3;r++)for(int t=0;t<3;t++)for(int g=0;g<5;g++)for(int s=0;s<2;s++)for(int h=0;h<2;h++)for(int u=0;u<2;u++)for(int k=0;k<2;k++){
  const auto&x=a.a[r][t][g][s][h][u][k];const auto&y=b.a[r][t][g][s][h][u][k];if(x.n!=y.n||x.x!=y.x||x.y!=y.y||x.xx!=y.xx||x.xy!=y.xy)throw runtime_error("moment parity");
 }
}
int main(int argc,char**argv){try{
 Tape t(argv[1]);size_t offset=stoull(argv[2]),n=stoull(argv[3]);if(offset+n>t.n)throw runtime_error("range");
 const Q*q=t.q+offset;Market m;R123Geometry h;vector<int>offers;
 for(size_t i=0;i<n;i++){m.advance(q[i]);h.advance(q[i]);if(m.events||h.mask)offers.push_back(i);}
 auto run=[&](bool fast){Recip r;FastVirtual fv(q);VirtualBooks ref;size_t k=0;auto start=chrono::steady_clock::now();
  for(size_t i=0;i<n;i++){r.expire(q[i].t);if(fast)fv.advance(i,r);else ref.advance(q[i],r);
   if(k<offers.size()&&i==size_t(offers[k])){
    Pub p{};int g=k%4;for(int b=0;b<3;b++)for(int s=0;s<2;s++)for(int h=0;h<2;h++){p.ok[b][s][h]=(k+s+h+b)%4!=0;p.v[b][s][h]=float((k*17+s*7+h*13+b*11)%101)/100;}
    if(fast)fv.add(i,q[i].t,g,p);else ref.add(q[i].t,g,p);++k;
   }
  }
  return tuple(r,chrono::duration<double>(chrono::steady_clock::now()-start).count(),fast?fv.censored:ref.censored,fast?fv.pending.size():ref.q.size());
 };
 auto [a,sa,ca,pa]=run(false);auto [b,sb,cb,pb]=run(true);equal(a,b);if(ca!=cb||pa!=pb)throw runtime_error("pending/censor parity");
 cout<<"{\"quotes\":"<<n<<",\"opportunities\":"<<offers.size()<<",\"profit_maturity\":"<<a.maturity[PBOOK]<<",\"loss_maturity\":"<<a.maturity[LBOOK]<<",\"censored\":"<<ca<<",\"pending\":"<<pa<<",\"reference_s\":"<<sa<<",\"new_s\":"<<sb<<",\"exact\":true}\n";
 }catch(exception&e){cerr<<e.what()<<"\n";return 1;}}
