#include <bits/stdc++.h>
using namespace std;
struct V6Row{int64_t dt,t;int32_t f,valid,sel,base_side,g[5];float p[12];int32_t y[2];};
struct V7Out{int32_t side;float score,actual,virt;};
int aovl_source_month(int64_t t){return int(t/2600000000LL);}
#include "source_policy.hpp"
using namespace tl_event_policy;
uint64_t checks=0;double largest=0;
void near(double a,double b){checks++;largest=max(largest,abs(a-b));if(!isfinite(a)||abs(a-b)>3e-9*(1+abs(b))){cerr<<a<<" vs "<<b<<" at "<<checks<<"\n";throw runtime_error("all route oracle");}}
int main(){
 auto p=make_unique<Plane>();vector<EvidencePacket> all;mt19937 rng(20261220);int64_t t=2597000000LL;
 auto no=[](size_t,Row&,int){return false;};
 auto verify=[&](int64_t now){
  auto&m=*p->month;
  for(int h=0;h<2;h++){double half=h?21600000.:1800000.;
   for(int k=3;k<9;k++){double n[2]{},w[2]{},u[2]{},vn=0,vr=0;
    for(auto&e:all){auto&i=e.i;int s=i.s6[k];if(s<0||now-i.fill>=adaptive_limit)continue;double d=exp2(-double(now-i.learned)/half);n[s]+=d;w[s]+=d*i.res6[0][s];u[s]+=d*i.res6[1][s];if(i.best>=0){vn+=d;vr+=d*i.rv;}}
    auto&a=m.books[k].stat[h][0];if(a.last!=now)a.decay(now,half);for(int s=0;s<2;s++){near(a.n[s],n[s]);near(a.rw[s],w[s]);near(a.ru[s],u[s]);}near(a.vn,vn);near(a.vr,vr);
   }
   for(int md=0;md<2;md++){
    for(int k=5;k<12;k++){double n[2]{},w[2]{},u[2]{},vn[2]{},vr[2]{};
     for(auto&e:all){auto&i=e.i;int s=i.s7[12*md+k];if(s<0||now-i.fill>=adaptive_limit)continue;double d=exp2(-double(now-i.learned)/half);n[s]+=d;w[s]+=d*i.res7[md][0][s];u[s]+=d*i.res7[md][1][s];if(i.best>=0)for(int j=0;j<2;j++){vn[j]+=d*i.w7;vr[j]+=d*i.w7*i.res7[md][2][j];}}
     auto&a=m.m7[md][k].s[h][0];if(a.last!=now)a.decay(now,half);for(int s=0;s<2;s++){near(a.an[s],n[s]);near(a.aw[s],w[s]);near(a.au[s],u[s]);near(a.vn[s],vn[s]);near(a.vs[s],vr[s]);}
    }
    for(int k=4;k<6;k++){double n[2]{},w[2]{},u[2]{},vn=0,vs=0;
     for(auto&e:all){auto&i=e.i;int s=i.s8[6*md+k];if(s<0||now-i.fill>=adaptive_limit)continue;double d=exp2(-double(now-i.learned)/half);n[s]+=d;w[s]+=d*i.win[s];u[s]+=d*i.cash[s];if(i.best>=0){vn+=d;vs+=d*(i.best?1.:-1.);}}
     auto&a=p->e8[md][k].book[h][0];if(a.last!=now)a.decay(now,half);for(int s=0;s<2;s++){near(a.n[s],n[s]);near(a.win[s],w[s]);near(a.cash[s],u[s]);}near(a.vn,vn);near(a.vs,vs);
    }
    for(int k=0;k<2;k++){double n[9]{},w[9]{},u[9]{},v[9]{},c[9]{};
     for(auto&e:all){auto&i=e.i;auto&f=i.fdb[md][k];int s=f.side;if(s<0||now-i.fill>=adaptive_limit)continue;double d=exp2(-double(now-i.learned)/half);for(int j=0;j<9;j++){int a=(f.mask>>j)&1;if(a==s){n[j]+=d;w[j]+=d*i.win[s];u[j]+=d*i.cash[s];}if(i.best>=0){v[j]+=d*i.w8;c[j]+=d*i.w8*(a==i.best);}}}
     auto&a=p->x8[md][k].b[h][0];if(a.last!=now)a.decay(now,int64_t(half));for(int j=0;j<9;j++){near(a.n[j],n[j]);near(a.w[j],w[j]);near(a.u[j],u[j]);near(a.v[j],v[j]);near(a.c[j],c[j]);}
    }
   }
  }
  for(int k=0;k<7;k++){double sum[5]{},v[5]{},n[5]{};
   double loss[6]{},en[6]{},an[2][6]{},aw[2][6]{},au[2][6]{},vn[2][6]{},vl[2][6]{};
   for(auto&e:all){auto&i=e.i;int s=i.s6[9+k];if(s<0||now-i.fill>=adaptive_limit)continue;double d=exp2(-double(now-i.learned)/7200000.);
    for(int j=0;j<6;j++){if((i.ex[j]>0)==bool(s)){an[s][j]+=d;aw[s][j]+=d*i.win[s];au[s][j]+=d*i.cash_tanh[s];}
     if(i.best>=0){double w=d*e.value[s],prob=clamp((1+i.ex[j])*.5,0.,1.),sup=clamp((1+(i.best?1:-1)*i.ex[j])*.5,0.,1.);
      loss[j]+=w*(prob-i.best)*(prob-i.best);en[j]+=w;vn[i.best][j]+=w;vl[i.best][j]+=w*(1-sup)*(1-sup);}
    }
   }
   auto&eb=m.streams[k].e[0];if(eb.last!=now)eb.decay(now);auto&ab=m.streams[k].asym[0];if(ab.last!=now)ab.decay(now);
   for(int j=0;j<6;j++){near(eb.loss[j],loss[j]);near(eb.n[j],en[j]);for(int s=0;s<2;s++){near(ab.an[s][j],an[s][j]);near(ab.aw[s][j],aw[s][j]);near(ab.au[s][j],au[s][j]);near(ab.vn[s][j],vn[s][j]);near(ab.vl[s][j],vl[s][j]);}}
   for(auto&e:all){auto&i=e.i;int s=i.s6[9+k];if(s<0||now-i.fill>=adaptive_limit)continue;for(int j:{s,2+s}){n[j]++;sum[j]+=i.grad[j];v[j]+=.003*i.grad[j]*i.grad[j];}if(i.best>=0){double g=clamp((i.best-e.vp)*e.value[s],-2.,2.);n[4]++;sum[4]+=g;v[4]+=.003*g*g;}}
   for(int j=0;j<5;j++){auto&a=j<2?m.streams[k].hit[j]:j<4?m.streams[k].cash[j-2]:m.streams[k].perfect;
    near(a.live,n[j]);near(a.sum[0],sum[j]);near(a.v[0],v[j]);near(a.w[0],clamp((j==4?.0018:.0015)*sum[j]/(.15+sqrt(v[j])),-.8,.8));}
  }
 };
 for(int k=0;k<1200;k++){t+=10000+rng()%4000;p->mature(t,k,no);Pending z{};Row r{};r.t=t-32000;r.dt=r.t-100;r.valid=1;r.g[0]=0;r.g[1]=1+rng()%54;r.g[2]=55+rng()%64;r.g[3]=119+rng()%48;r.g[4]=167+rng()%96;
  for(auto&a:r.p)a=float(rng()%1000)/1000;r.y[0]=int(rng()%600)-300;r.y[1]=int(rng()%600)-300;
  for(auto&a:z.f.x)a=float(int(rng()%200)-100)/100;for(auto&h:z.h)for(auto&a:h.p)a=float(rng()%1000)/1000;
  for(auto&a:z.s6)a=int(rng()%3)-1;for(auto&a:z.s7)a=int(rng()%3)-1;for(auto&a:z.s8)a=int(rng()%3)-1;
  for(auto&f:z.fdb)for(auto&a:f){a.side=int(rng()%3)-1;a.ctx={0,1,263,279};for(auto&j:a.advice)j=rng()%2;}
  auto e=evidence_packet(z,r,t);apply_evidence(*p->month,p->e8,p->x8,e,t,1);p->impulses.push_back(e);all.push_back(e);
  if(k%20==0)verify(t);
  while(p->expired_head){p->impulses.pop_front();--p->expired_head;}
 }
 p->mature(t+adaptive_limit,1201,no);verify(t+adaptive_limit);
 if(p->expired!=all.size())throw runtime_error("not all expired");
 cout<<"PASS "<<checks<<" independent route-specific comparisons, all 35 adaptive policies, both decay scales, 5 V6 head channels, crossed month boundary; maximum absolute error "<<largest<<"\n";
}
