// Generated within tl_event_policy, after the independent specialist types.
// One shared, derived sufficient-statistics packet. No raw quote/path/ledger
// history, no teacher label prefix and no model-input reconstruction.
constexpr int64_t adaptive_limit=3600000, pending_limit=120000;
struct CompactAdvice { int8_t side=-1; array<uint16_t,4> ctx{}; uint16_t mask=0; };
struct Impulse {
 int64_t fill=0,learned=0;
 array<uint16_t,5> g{}; array<array<uint16_t,7>,2> g7{};
 array<int8_t,16> s6{};array<int8_t,24> s7{};array<int8_t,12> s8{};
 CompactAdvice fdb[2][2]{};
 Feature f{}; // coordinates of the gradient outer product, not raw market data
 double win[2]{},cash[2]{},cash_tanh[2]{},res6[2][2]{},rv=0;
 double res7[2][3][2]{},ex[6]{},grad[5]{},vweight=0,w7=0,w8=0;
 int8_t best=-1;
};
struct GradientPacket { double g[5][NF+1]{},sq[5][NF+1]{}; explicit GradientPacket(const Impulse&i){
 for(int k=0;k<5;k++)for(int j=0;j<=NF;j++){double z=i.grad[k]*(j?i.f.x[j-1]:1.);g[k][j]=z;sq[k][j]=.003*z*z;}
}};
inline Impulse make_impulse(const Pending&p,const Row&r,int64_t t){
 Impulse i;i.fill=r.t;i.learned=t;i.s6=p.s6;i.s7=p.s7;i.s8=p.s8;i.f=p.f;
 int b=r.y[1]>r.y[0];if(r.y[b]>0&&r.y[0]!=r.y[1])i.best=b;
 for(int j=0;j<5;j++)i.g[j]=r.g[j];
 auto e=experts(r);copy(e.begin(),e.end(),i.ex);
 for(int s=0;s<2;s++){
  i.win[s]=r.y[s]>0;i.cash[s]=utility(r.y[s]);i.cash_tanh[s]=tanh(i.cash[s]);
  i.res6[0][s]=i.win[s]-r.p[3+s];i.res6[1][s]=i.cash[s]-r.p[5+s];
  // Independent frozen residual gradients: older fitted weights cannot flow
  // into the newest impulse. Retain direction, channels, rates and clipping.
  i.grad[s]=clamp(i.win[s]-clamp(double(r.p[3+s]),.01,.99),-2.,2.);
  i.grad[2+s]=clamp(i.res6[1][s],-2.,2.);
 }
 if(i.best>=0){i.rv=(b?1.:-1.)-virtualPrior(r);i.w7=1+min(3.,abs(double(r.y[1])-r.y[0])/100.);i.w8=1+min(2.,abs(double(r.y[1])-r.y[0])/100.);/* V6 weight is chosen-side specific below. */}
 for(int md=0;md<2;md++){
  auto a=seven::groups(r,p.h[md]);for(int k=0;k<7;k++)i.g7[md][k]=a[k];
  for(int s=0;s<2;s++){i.res7[md][0][s]=i.win[s]-p.h[md].p[s];i.res7[md][1][s]=i.cash[s]-p.h[md].p[2+s];i.res7[md][2][s]=(b==s)-p.h[md].p[4+s];}
  for(int k=0;k<2;k++){const auto&f=p.fdb[md][k];auto&o=i.fdb[md][k];o.side=f.side;for(int j=0;j<4;j++)o.ctx[j]=f.ctx[j];for(int j=0;j<8+1;j++)o.mask|=uint16_t(f.advice[j]!=0)<<j;}
 }
 // V6 virtual teacher weight depends on the selected directional residual.
 // Record it by direction, not individual trade outcomes.
 i.vweight=i.best>=0?1.:0.;
 return i;
}
// V6 original virtual weighting needs the clipped missed cash value on each
// direction. It is a statistic, not a recoverable trade record.
struct EvidencePacket { Impulse i; double value[2]{},vp=0; };
inline EvidencePacket evidence_packet(const Pending&p,const Row&r,int64_t t){
 EvidencePacket e;e.i=make_impulse(p,r,t);e.vp=(virtualPrior(r)+1)*.5;
 if(e.i.best>=0)for(int s=0;s<2;s++)e.value[s]=1+min(2.,max(0.,(double(r.y[e.i.best])-r.y[s])/100.));
 return e;
}
template<class T,class F>inline void cell(T&z,int64_t t,double half,int sign,F f){
 // Decay once for this timestamp; write-journal even for same-time delivery.
 if(z.last!=t)z.decay(t,half);else touch(z);
 if(sign<0&&!z.live)throw logic_error("finite specialist underflow");
 f(z);if(sign>0)++z.live;else if(!--z.live){z=T{};z.last=t;}
}
template<class T,class F>inline void cell(T&z,int64_t t,int sign,F f){
 if(z.last!=t)z.decay(t);else touch(z);
 if(sign<0&&!z.live)throw logic_error("finite specialist underflow");
 f(z);if(sign>0)++z.live;else if(!--z.live){z=T{};z.last=t;}
}
inline void accumulate_head(Head&h,const double*g,const double*sq,double step,int sign){
 touch(h);if(sign<0&&!h.live)throw logic_error("finite gradient underflow");
 if(sign>0)++h.live;else if(!--h.live){h=Head{};return;}
 for(int k=0;k<=NF;k++){h.sum[k]+=sign*g[k];h.v[k]=max(0.,h.v[k]+sign*sq[k]);h.w[k]=clamp(step*h.sum[k]/(.15+sqrt(h.v[k])),-.8,.8);}
}
// Every route keeps its own authority, schedule, state, and directional
// calibration. Only the evidence and its time weights are shared.
inline void apply_evidence(Month&m,eight::Engine (&e8)[2][6],eight::Experts (&x8)[2][2],const EvidencePacket&ev,int64_t t,int sign){
 const auto&i=ev.i;double age=double(t-i.learned);if(age<0)throw logic_error("finite impulse future");
 const double half[2]={1800000.,21600000.};
 double d[2]={sign*exp2(-age/half[0]),sign*exp2(-age/half[1])};
 double d2=sign*exp2(-age/7200000.);
 GradientPacket grad(i);
 for(int k=3;k<9;k++){int s=i.s6[k];if(s<0)continue;
  for(int h=0;h<2;h++)for(int g:i.g)cell(m.books[k].stat[h][g],t,half[h],sign,[&](Stat&z){z.n[s]+=d[h];z.rw[s]+=d[h]*i.res6[0][s];z.ru[s]+=d[h]*i.res6[1][s];if(i.best>=0){z.vn+=d[h];z.vr+=d[h]*i.rv;}});
 }
 for(int k=0;k<7;k++){int s=i.s6[k+9];if(s<0)continue;auto&b=m.streams[k];
  accumulate_head(b.hit[s],grad.g[s],grad.sq[s],.0015,sign);accumulate_head(b.cash[s],grad.g[s+2],grad.sq[s+2],.0015,sign);
  const double value=ev.value[s];double virtgrad=clamp((i.best-ev.vp)*value,-2.,2.);
  if(i.best>=0){double g[NF+1],sq[NF+1];for(int j=0;j<=NF;j++){g[j]=virtgrad*(j?i.f.x[j-1]:1.);sq[j]=.003*g[j]*g[j];}accumulate_head(b.perfect,g,sq,.0018,sign);}
  for(int g:i.g){
   cell(b.asym[g],t,sign,[&](SideAuthority&z){for(int k=0;k<6;k++){if((i.ex[k]>0)==bool(s)){z.an[s][k]+=d2;z.aw[s][k]+=d2*i.win[s];z.au[s][k]+=d2*i.cash_tanh[s];}if(i.best>=0){double support=clamp((1+(i.best?1:-1)*i.ex[k])*.5,0.,1.);z.vn[i.best][k]+=d2*value;z.vl[i.best][k]+=d2*value*(1-support)*(1-support);}}});
   if(i.best>=0)cell(b.e[g],t,sign,[&](Expert&z){for(int k=0;k<6;k++){double prob=clamp((i.ex[k]+1)*.5,0.,1.);z.loss[k]+=d2*value*(prob-i.best)*(prob-i.best);z.n[k]+=d2*value;}});
  }
 }
 for(int md=0;md<2;md++){
  for(int k=5;k<12;k++){int s=i.s7[12*md+k];if(s<0)continue;
   for(int h=0;h<2;h++)for(int g:i.g7[md])cell(m.m7[md][k].s[h][g],t,half[h],sign,[&](seven::Stat2&z){z.an[s]+=d[h];z.aw[s]+=d[h]*i.res7[md][0][s];z.au[s]+=d[h]*i.res7[md][1][s];if(i.best>=0)for(int j=0;j<2;j++){z.vn[j]+=d[h]*i.w7;z.vs[j]+=d[h]*i.w7*i.res7[md][2][j];}});
  }
  for(int k=4;k<6;k++){int s=i.s8[6*md+k];if(s<0)continue;
   for(int h=0;h<2;h++)for(int g:i.g)cell(e8[md][k].book[h][g],t,half[h],sign,[&](eight::State&z){z.n[s]+=d[h];z.win[s]+=d[h]*i.win[s];z.cash[s]+=d[h]*i.cash[s];if(i.best>=0){z.vn+=d[h];z.vs+=d[h]*(i.best?1.:-1.);}});
  }
  for(int k=0;k<2;k++){const auto&f=i.fdb[md][k];int s=f.side;if(s<0)continue;
   for(int h=0;h<2;h++)for(int g:f.ctx)cell(x8[md][k].b[h][g],t,half[h],sign,[&](eight::Stats&z){for(int j=0;j<eight::E;j++){int a=(f.mask>>j)&1;if(a==s){z.n[j]+=d[h];z.w[j]+=d[h]*i.win[s];z.u[j]+=d[h]*i.cash[s];}if(i.best>=0){z.v[j]+=d[h]*i.w8;z.c[j]+=d[h]*i.w8*(a==i.best);}}});
  }
 }
}
