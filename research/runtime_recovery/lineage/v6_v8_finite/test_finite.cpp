#include <bits/stdc++.h>
using namespace std;
struct V6Row{int64_t dt,t;int32_t f,valid,sel,base_side,g[5];float p[12];int32_t y[2];};
struct V7Out{int32_t side;float score,actual,virt;};
int aovl_source_month(int64_t t){return int(t/2600000000LL);}
#include "source_policy.hpp"
using namespace tl_event_policy;
void require(bool b,const char*m){if(!b)throw runtime_error(m);}
void near(double a,double b,double tol=2e-9){if(!isfinite(a)||abs(a-b)>tol*(1+abs(b))){cerr<<setprecision(17)<<a<<" vs "<<b<<"\n";throw runtime_error("independent sum deviation");}}
int main(){
 auto p=make_unique<Plane>();mt19937 gen(142);vector<EvidencePacket> history;
 mt19937 rng(25);int64_t t=1000000000;uint64_t checks=0;double maxerr=0;
 auto oracle=[&](int64_t now){
  double n=0,rw=0,ru=0,ng=0,gg=0,vv=0,n7=0,w7=0,n8=0,exn=0;
  for(const auto&e:history){const auto&i=e.i;if(now-i.fill>=adaptive_limit)continue;double d=exp2(-double(now-i.learned)/1800000.);
   if(i.s6[3]==0){n+=d;rw+=d*i.res6[0][0];ru+=d*i.res6[1][0];}
   if(i.s6[9]==0){ng++;gg+=i.grad[0];vv+=.003*i.grad[0]*i.grad[0];}
   if(i.s7[5]==0){n7+=d;w7+=d*i.res7[0][0][0];}
   if(i.s8[4]==0)n8+=d;
   if(i.fdb[0][0].side>=0&&(i.fdb[0][0].mask&1)==i.fdb[0][0].side)exn+=d;
  }
  auto&m=*p->month;
  auto&a=m.books[3].stat[0][0];if(a.last!=now)a.decay(now,1800000.);
  if(abs(a.n[0]-n)>1e-6)cerr<<"v6 fixed "<<now<<" checks "<<checks<<"\n";near(a.n[0],n);near(a.rw[0],rw);near(a.ru[0],ru);maxerr=max(maxerr,abs(a.rw[0]-rw));
  auto&head=m.streams[0].hit[0];if(head.live!=ng)cerr<<"head "<<now<<" checks "<<checks<<"\n";near(head.live,ng);near(head.sum[0],gg);near(head.v[0],vv);near(head.w[0],clamp(.0015*gg/(.15+sqrt(vv)),-.8,.8));
  auto&b=m.m7[0][5].s[0][0];if(b.last!=now)b.decay(now,1800000.);if(abs(b.an[0]-n7)>1e-6)cerr<<"seven "<<now<<" checks "<<checks<<"\n";near(b.an[0],n7);near(b.aw[0],w7);
  auto&c=p->e8[0][4].book[0][0];if(c.last!=now)c.decay(now,1800000.);if(abs(c.n[0]-n8)>1e-6)cerr<<"eight "<<now<<" checks "<<checks<<"\n";near(c.n[0],n8);
  auto&d=p->x8[0][0].b[0][0];if(d.last!=now)d.decay(now,1800000);if(abs(d.n[0]-exn)>1e-6)cerr<<"eight expert "<<now<<" checks "<<checks<<"\n";near(d.n[0],exn);
  checks+=11;
 };
 auto no=[](size_t,Row&,int){return false;};
 for(int k=0;k<4000;k++){
  t+=2000+rng()%4000;
  p->mature(t,k,no);
  Pending z{};Row r{};r.dt=t-33000;r.t=t-32000;r.valid=1;r.g[0]=0;r.g[1]=1+rng()%54;r.g[2]=55+rng()%64;r.g[3]=119+rng()%48;r.g[4]=167+rng()%96;
  for(float&v:r.p)v=float(rng()%900+50)/1000;
  r.y[0]=int(rng()%500)-250;r.y[1]=int(rng()%500)-250;
  for(float&v:z.f.x)v=float(int(rng()%200)-100)/100;
  for(auto&h:z.h)for(float&v:h.p)v=float(rng()%100)/100;
  z.s6.fill(-1);z.s7.fill(-1);z.s8.fill(-1);
  z.s6[3]=rng()%2;z.s6[9]=rng()%2;z.s7[5]=rng()%2;z.s8[4]=rng()%2;
  for(auto&f:z.fdb)for(auto&a:f)a.side=-1;
  auto&f=z.fdb[0][0];f.side=rng()%2;f.ctx={0,1,263,279};for(auto&a:f.advice)a=rng()%2;
  auto e=evidence_packet(z,r,t);apply_evidence(*p->month,p->e8,p->x8,e,t,1);p->impulses.push_back(e);history.push_back(e);
  oracle(t);
  while(p->expired_head){p->impulses.pop_front();--p->expired_head;}
 }
 require(p->expired>0,"expiry exercised");cout<<"PASS "<<checks<<" independent direct-sum checks; expired "<<p->expired<<"; max residual error "<<maxerr<<"\n";
 // Journal preview expiry rolls back; exact expiration must then be permanent.
 t=history.back().i.fill+adaptive_limit-1;p->mature(t,4001,no);oracle(t);
 require(p->impulses.size()-p->expired_head==1,"one impulse remains one ms before cutoff");
 auto copy=make_unique<Plane>(*p);p->preview_size=p->queue.size();p->preview_impulses=p->impulses.size();p->preview=true;active=&p->journal;
 p->mature(t+1,4002,no);require(p->month->books[3].stat[0][0].live==0,"preview expire");p->end();
 require(p->month->books[3].stat[0][0].live==copy->month->books[3].stat[0][0].live,"rollback");
 p->mature(t+1,4002,no);oracle(t+1);require(p->month->streams[0].hit[0].live==0,"empty gradient");require(p->x8[0][0].b[0][0].live==0,"empty expert");
 // Delayed label cannot be admitted before its ordinal is received. Two-minute
 // stale packet dropped. Month bank identity is independent of date.
 auto q=make_unique<Plane>();Pending z{};z.row.t=1000000;z.row.valid=0;z.s6.fill(-1);z.s7.fill(-1);z.s8.fill(-1);z.s6[3]=0;z.row.g[0]=0;z.row.g[1]=1;z.row.g[2]=55;z.row.g[3]=119;z.row.g[4]=167;for(auto&f:z.fdb)for(auto&a:f)a.side=-1;
 q->queue.push_back(z);
 auto label=[](size_t,Row&r,int d){if(d<10)return false;r.valid=1;r.y[0]=100;r.y[1]=-100;return true;};
 q->mature(1032000,9,label);require(q->head==0&&q->added==0,"future label withheld");
 q->mature(1032100,10,label);require(q->head==1&&q->added==1,"teacher delivered once");
 q->queue.push_back(z);q->mature(1120000,20,label);require(q->stale==1&&q->added==1,"stale pending discarded");
 require(&q->bank(1000000)==&q->bank(3000000000LL),"calendar-neutral bank");
 cout<<"PASS exact cutoff, speculative expiry isolation, delayed ordinal, stale packet, calendar-neutral state; impulse "<<sizeof(EvidencePacket)<<" bytes, pending "<<sizeof(Pending)<<" bytes\n";
}
