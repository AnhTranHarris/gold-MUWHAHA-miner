// Generated from original source formulas; no learned coefficients, thresholds or policies removed.
#pragma once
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

struct Stat{uint32_t live=0;int64_t last=0; double n[2]{},rw[2]{},ru[2]{},vn=0,vr=0; void decay(int64_t t,double half){touch(*this);if(last && t<last)throw runtime_error("time reversal");double a=last?exp2(-double(t-last)/half):1;for(int s=0;s<2;s++){n[s]*=a;rw[s]*=a;ru[s]*=a;}vn*=a;vr*=a;last=t;}};
struct Book{array<array<Stat,NG>,2> stat{};};
struct Policy{string name;int type;double threshold;bool dyn;};
const array<Policy,MAX> policies={{{"v4",0,0,false},{"Actual_static",1,0,false},{"Dual_static",2,0,false},{"Actual_memory",3,0,false},{"Dual_context",4,0,false},{"Dual_multiscale",5,0,false},{"Dual_disagreement",6,0,false},{"Dual_dynamic",6,.48723022949927636,true},{"Dual_broad",6,.418054070610155,true}}};
double val(double v){return clamp(v,-1.,1.);} double utility(int cents){return asinh(cents/100.);}
double virtualPrior(const Row&r){return clamp(double(r.p[8]-r.p[7]),-1.,1.);}
struct Resid{double win[2]{},u[2]{},v=0;};

Resid query(Book&b,const Row&r,int type){Resid out;int levels=type>=5?5:2;int horizons=type>=5?2:1;double wt=0;for(int h=0;h<horizons;h++)for(int k=0;k<levels;k++){auto &x=b.stat[h][r.g[k]];if(x.last!=r.dt)x.decay(r.dt,h?21600000.:1800000.);double w=(k==0?.35:k==1?.9:k==2?1.:k==3?1.15:1.1)*(h?.65:1.);wt+=w;for(int s=0;s<2;s++){out.win[s]+=w*x.rw[s]/(x.n[s]+32);out.u[s]+=w*x.ru[s]/(x.n[s]+32);}out.v+=w*x.vr/(x.vn+32);}for(int s=0;s<2;s++){out.win[s]/=wt;out.u[s]/=wt;}out.v/=wt;return out;}

inline Out fixed_step(Book&book,int64_t(&slots)[3],const Row&z,const Policy&p){touch(slots);double d=2*z.p[0]-1;double a=0,v=0;int s=z.base_side;if(p.type){Resid e;if(p.type>=3)e=query(book,z,p.type);double win0=clamp(z.p[3]+e.win[0],0.,1.),win1=clamp(z.p[4]+e.win[1],0.,1.);double u0=z.p[5]+e.u[0],u1=z.p[6]+e.u[1];a=.65*(win1-win0)+.35*tanh(u1-u0);v=clamp(virtualPrior(z)+e.v,-1.,1.);double base=.5*d+.25*(2*z.p[9]-1)+.25*(2*z.p[10]-1);double g=.55*base+.45*a;if(p.type==2||p.type>=4)g=.45*base+.35*a+.2*v;if(p.type>=6){double disagreement=(z.p[0]>.5)!=(z.p[10]>.5)||(z.p[0]>.5)!=(z.p[11]>.5);double w=disagreement?.45:.12;g=(1-w)*(.55*base+.45*a)+w*v;}s=g>0?1:0;d=g;}
 bool selected=z.sel;if(p.dyn){double op=z.p[1+s]; // rank with incremental reliability signal relative to static prediction; retain parent threshold and slots
 op+=.035*(s?1:-1)*a+.025*(s?1:-1)*v; selected=false;if(op>=p.threshold){int k=-1;for(int u=0;u<3;u++)if(slots[u]<z.dt){k=u;break;}if(k>=0){if(z.t-z.dt>2000)slots[k]=z.dt+2000;else{selected=true;slots[k]=z.t+30000;}}}}
 return {selected?s:-1,float(d),float(a),float(v)};}
constexpr int NF=54;
struct Feature {float x[NF];};
struct Head{array<double,NF+1>w{},v{},sum{};uint32_t live=0;
 double eval(const Feature&x)const{double z=w[0];for(int k=0;k<NF;k++)z+=w[k+1]*x.x[k];return clamp(z,-2.,2.);}
};
struct Expert{uint32_t live=0;int64_t last=0;array<double,6> loss{},n{};void decay(int64_t t){touch(*this);double d=last?exp2(-double(t-last)/7200000.):1.;for(int k=0;k<6;k++){loss[k]*=d;n[k]*=d;}last=t;}};
array<double,6> experts(const Row&r){return {2*r.p[0]-1,2*r.p[9]-1,2*r.p[10]-1,2*r.p[11]-1,virtualPrior(r),.65*(r.p[4]-r.p[3])+.35*tanh(r.p[6]-r.p[5])};}
double sigmoid(double z){return 1/(1+exp(-clamp(z,-20.,20.)));}double logit(double p){p=clamp(p,.01,.99);return log(p/(1-p));}
struct SideAuthority{uint32_t live=0;int64_t last=0;double an[2][6]{},aw[2][6]{},au[2][6]{},vn[2][6]{},vl[2][6]{};void decay(int64_t t){touch(*this);double d=last?exp2(-double(t-last)/7200000.):1.;for(int j=0;j<2;j++)for(int k=0;k<6;k++){an[j][k]*=d;aw[j][k]*=d;au[j][k]*=d;vn[j][k]*=d;vl[j][k]*=d;}last=t;}};
struct StreamBook{Head hit[2],cash[2],perfect; array<Expert,NG> e{};array<SideAuthority,NG> asym{};};
array<double,2> actualPred(const StreamBook&b,const Row&r,const Feature&f,int side){return {sigmoid(logit(r.p[3+side])+b.hit[side].eval(f)),r.p[5+side]+b.cash[side].eval(f)};}
double virtPred(const StreamBook&b,const Row&r,const Feature&f){return sigmoid(logit((virtualPrior(r)+1)*.5)+b.perfect.eval(f));}

double asymmetric(StreamBook&b,const Row&r,int s){auto x=experts(r);double sum=0,den=0;for(int k=0;k<6;k++){double an=0,aw=0,au=0,vn=0,vl=0;for(int g:r.g){auto &a=b.asym[g];if(a.last!=r.dt)a.decay(r.dt);an+=a.an[s][k];aw+=a.aw[s][k];au+=a.au[s][k];vn+=a.vn[s][k];vl+=a.vl[s][k];}double reward=(.65*(aw-.8*an)+.35*(au-.4*an))/(an+40.);double loss=(vl+10)/(vn+40.);double w=exp(6*reward-8*loss);sum+=w*clamp((1+(s?1:-1)*x[k])*.5,0.,1.);den+=w;}return sum/den;}
double authority(StreamBook&b,const Row&r){auto x=experts(r);double num=0,den=0;for(int k=0;k<6;k++){double loss=0,n=0;for(int g:r.g){auto &e=b.e[g];if(e.last!=r.dt)e.decay(r.dt);loss+=e.loss[k];n+=e.n[k];}double w=exp(-12.*(loss+25*.25)/(n+25));num+=w*x[k];den+=w;}return num/den;}

inline Out stream_step(StreamBook&b,int64_t(&slots)[3],const Row&z,const Feature&f,int mode){touch(slots);auto p0=actualPred(b,z,f,0),p1=actualPred(b,z,f,1);double a=.65*(p1[0]-p0[0])+.35*tanh(p1[1]-p0[1]);double v=2*virtPred(b,z,f)-1.;double old=.5*(2*z.p[0]-1)+.25*(2*z.p[9]-1)+.25*(2*z.p[10]-1);double e=authority(b,z);double d=mode==0?.5*old+.3*a+.2*v:mode==1?.45*e+.35*a+.2*v:.40*old+.25*a+.35*(.5*v+.5*e);if(mode>=5){double buy=asymmetric(b,z,0),sell=asymmetric(b,z,1);d=.45*(sell-buy)+.35*a+.20*v;}int side=d>0;bool sel=z.sel;if(mode==3||mode==4||mode==6){double op=z.p[1+side]+.035*(side?1:-1)*a+.025*(side?1:-1)*v;sel=false;double th=(mode==3||mode==6)?.48723022949927636:.418054070610155;if(op>=th){int k=-1;for(int u=0;u<3;u++)if(slots[u]<z.dt){k=u;break;}if(k>=0){if(z.t-z.dt>2000)slots[k]=z.dt+2000;else{sel=true;slots[k]=z.t+30000;}}}}return {sel?side:-1,float(d),float(a),float(v)};}
namespace seven {
constexpr int K=14, G=512;
struct Heads{float p[K];};
struct Stat2{uint32_t live=0;int64_t last=0;double an[2]{},aw[2]{},au[2]{},vn[2]{},vs[2]{};void decay(int64_t t,double half){touch(*this);if(last&&t<last)throw runtime_error("time reversal");double k=last?exp2(-double(t-last)/half):1.;for(int s=0;s<2;s++){an[s]*=k;aw[s]*=k;au[s]*=k;vn[s]*=k;vs[s]*=k;}last=t;}};
struct Memory{array<array<Stat2,G>,2> s{};};
struct Evidence{double w[2]{},u[2]{},v[2]{};};
struct Policy7{const char*name;int type;int schedule;double th;};
const vector<Policy7> pol={{"R17_actual",1,0,0},{"R18_virtual",2,0,0},{"R19_ridge",3,0,0},{"R19_tree",4,0,0},{"R19_joint",5,0,0},{"R20_dual_memory",6,0,0},{"R20_deferral",7,0,0},{"R20_deferral_cash",8,0,0},{"R21_broad_matched",7,1,0},{"R21_broad_cash",8,1,0},{"R21_dynamic",7,2,.48723022949927636},{"R21_dynamic_broad",7,2,.418054070610155}};
array<int,7> groups(const Row&r,const Heads&h){int sig=0;for(int k=10;k<14;k++)sig=sig*2+(h.p[k]>0);int conf=min(3,int(abs(h.p[10])*12));int state=(r.g[1]-1)%9;return {r.g[0],r.g[1],r.g[2],r.g[3],r.g[4],263+state*16+sig,407+sig*4+conf};}

Evidence query(Memory&b,const Row&r,const Heads&h){auto g=groups(r,h);Evidence e;double den=0;for(int k=0;k<2;k++)for(int i=0;i<7;i++){auto&z=b.s[k][g[i]];if(z.last!=r.dt)z.decay(r.dt,k?21600000.:1800000.);double w=(k?.65:1.)*(i==0?.3:i==6?1.25:1.);den+=w;for(int s=0;s<2;s++){e.w[s]+=w*z.aw[s]/(z.an[s]+25);e.u[s]+=w*z.au[s]/(z.an[s]+25);e.v[s]+=w*z.vs[s]/(z.vn[s]+35);}}for(int s=0;s<2;s++){e.w[s]/=den;e.u[s]/=den;e.v[s]/=den;}return e;}

inline Out policy_step(Memory&b,int64_t(&slots)[3],const Row&z,const Heads&f,const Out&parent,const Out&broad,const Policy7&p){touch(slots);int ps=parent.side>=0?parent.side:f.p[10]>0;double sign=ps?1.:-1.;Evidence e;if(p.type>=6)e=query(b,z,f);double win[2],cash[2],virt[2];for(int s=0;s<2;s++){win[s]=clamp(f.p[s]+e.w[s],0.,1.);cash[s]=f.p[2+s]+e.u[s];virt[s]=clamp(f.p[4+s]+e.v[s],0.,1.);}double a=.70*(win[1]-win[0])+.30*tanh(cash[1]-cash[0]);double v=virt[1]-virt[0];double old=.55*f.p[10]+.15*(f.p[11]+f.p[12]+f.p[13]);double ridge=f.p[6]+.13*f.p[7],tree=f.p[8]+.13*f.p[9];double d=old;
 if(p.type==1)d=.4*old+.6*a;
 if(p.type==2)d=.4*old+.35*a+.25*v;
 if(p.type==3)d=-sign*(ridge-.02*abs(old));
 if(p.type==4)d=-sign*(tree-.02*abs(old));
 if(p.type==5)d=-sign*(.5*ridge+.5*tree-.02*abs(old));
 if(p.type==6)d=.30*old+.45*a+.25*v;
 if(p.type==7||p.type==8){double cw=p.type==8?.30:.10;double change=.5*(f.p[6]+f.p[8])+cw*.5*(f.p[7]+f.p[9]);double d2=.55*a+.45*v;d=-sign*(.65*change-.35*sign*d2-.03*abs(old));}
 int side=d>0;bool sel=p.schedule==0?parent.side>=0:broad.side>=0;
 if(p.schedule==2){double op=z.p[1+side]+.06*(win[side]-.8)+.025*tanh(cash[side]-cash[1-side]);sel=false;if(op>=p.th){int k=-1;for(int s=0;s<3;s++)if(slots[s]<z.dt){k=s;break;}if(k>=0){if(z.t-z.dt>2000)slots[k]=z.dt+2000;else{sel=true;slots[k]=z.t+30000;}}}}
 return {sel?side:-1,float(d),float(a),float(v)};}
}
namespace eight {
struct Pred{float p[12];};
struct State{uint32_t live=0;double n[2]{},win[2]{},cash[2]{},vn=0,vs=0;int64_t last=0;void decay(int64_t t,double half){touch(*this);double a=last?exp2(-double(t-last)/half):1.;if(t<last)throw runtime_error("time reversal");for(int s=0;s<2;s++){n[s]*=a;win[s]*=a;cash[s]*=a;}vn*=a;vs*=a;last=t;}};

struct Engine{array<array<State,263>,2> book{}; double query(const Row&r){double a=0,v=0,den=0;for(int h=0;h<2;h++)for(int k=0;k<5;k++){auto&b=book[h][r.g[k]];if(b.last!=r.dt)b.decay(r.dt,h?21600000.:1800000.);double w=(h?.65:1.)*(k==0?.35:1.);double w0=(b.win[0]+16)/(b.n[0]+20),w1=(b.win[1]+16)/(b.n[1]+20);double u0=b.cash[0]/(b.n[0]+25),u1=b.cash[1]/(b.n[1]+25);a+=w*(.7*(w1-w0)+.3*tanh(u1-u0));v+=w*b.vs/(b.vn+40);den+=w;}return (.7*a+.3*v)/den;}};
inline Out route_step(Engine&mem,const Row&z,const Pred&pred,const Out&base,int m,int kind){if(base.side<0)return {-1,0,0,0};int s=base.side;double sign=s?1.:-1.;auto&f=pred.p;double raw=f[0]-f[1]+.10*f[2],joint=f[3]-f[4]+.10*f[5];double dual=.65*(f[8]-f[6])+.15*tanh(f[9]-f[7])+.2*(f[11]-f[10]);double score=0;if(m>1){switch(kind){case 0:score=joint;break;case 1:score=f[3]-1.15*f[4]+.10*f[5]-.005;break;case 2:score=raw;break;case 3:score=.55*joint+.25*raw-.20*sign*dual;break;case 4:score=.55*joint+.25*raw-.20*sign*dual-.45*sign*mem.query(z);break;case 5:score=.5*(f[3]-f[4]+.25*f[5])+.25*(f[0]-f[1]+.25*f[2])-.25*sign*dual-.35*sign*mem.query(z);break;}}else if(kind>=4){score=-sign*mem.query(z)-.03;}int side=score>0?1-s:s;return {side,float(score),float(dual),0};}
constexpr int E=9, G=320;
struct Feature{float f[72];};
struct Stats{uint32_t live=0;double n[E]{},w[E]{},u[E]{},v[E]{},c[E]{};int64_t last=0;void decay(int64_t t,int64_t half){touch(*this);if(t<last)throw runtime_error("time reversal");double a=last?exp2(-double(t-last)/half):1.;for(int i=0;i<E;i++){n[i]*=a;w[i]*=a;u[i]*=a;v[i]*=a;c[i]*=a;}last=t;}};
struct Feedback{int64_t t;int32_t valid,y[2],side;array<int,4> ctx;array<int,E> advice;};

struct Experts{array<array<Stats,G>,2> b{}; double vote(int64_t t,const array<int,4>&ctx,const array<int,E>&adv,bool cash){double a[E]{},v[E]{},den=0;for(int h=0;h<2;h++)for(int k=0;k<4;k++){auto&z=b[h][ctx[k]];if(z.last!=t)z.decay(t,h?21600000:1800000);double w=(h?.75:1.)*(k==0?.4:1.);den+=w;for(int e=0;e<E;e++){a[e]+=w*((z.w[e]+20)/(z.n[e]+25)-.8+(cash?.20:.08)*z.u[e]/(z.n[e]+25));v[e]+=w*((z.c[e]+20)/(z.v[e]+40)-.5);}}double sum=0,weight=0;for(int e=0;e<E;e++){double z=exp(clamp((4*a[e]+6*v[e])/den,-5.,5.));if(e==0)z*=1.6;sum+=z*(adv[e]?1.:-1.);weight+=z;}return sum/weight;}};
inline Feedback expert_advice(const Row&z,const Pred&pred,const Feature&geo_input,const Out*base,int m){int s=base[0].side;if(s<0)return Feedback{z.t,0,{0,0},-1,{},{}};auto&f=pred.p;array<int,E> adv{};for(int k=0;k<4;k++)adv[k]=base[k].side>=0?base[k].side:base[k].score>0;double raw=f[0]-f[1]+.1*f[2],joint=f[3]-f[4]+.1*f[5],dual=.65*(f[8]-f[6])+.15*tanh(f[9]-f[7])+.2*(f[11]-f[10]);adv[4]=m==1?s:raw>0?1-s:s;adv[5]=m==1?s:joint>0?1-s:s;adv[6]=m==1?s:dual>0;adv[7]=m==1?s:f[11]>f[10];adv[8]=m==1?s:f[8]>f[6];int ones=0;for(int v:adv)ones+=v;auto&a=geo_input.f;int geo=(a[2]>0)+2*(a[20]>0)+4*(a[38]>0)+8*(a[56]>0);array<int,4> ctx={0,z.g[1],263+geo,279+min(9,ones)};return {z.t,z.valid,{z.y[0],z.y[1]},s,ctx,adv};}
inline Out expert_step(Experts&mem,const Row&z,const Pred&pred,const Feature&geo_input,const Out*base,int m,int variant,Feedback&fdb){
 auto f=expert_advice(z,pred,geo_input,base,m);if(f.side<0)return {-1,0,0,0};
 double v=mem.vote(z.dt,f.ctx,f.advice,variant==1);int side=abs(v)>(variant?.12:.24)?v>0:f.side;
 f.side=side;fdb=f;return {side,float(v),0,0};}

}
// One pending source event, shared among the 16 V6, 24 V7 and 16 adaptive
// V8 policies. Every policy retains its own independent state and outputs.
struct Input {
 Row row{};Feature f{};seven::Heads h[2]{};Out par7[2]{};
 eight::Pred p8[2]{};eight::Feature geo{};Out par8[2][4]{};
 double robust[2][2]{},score[2][2]{},threshold[2][2]{},side[2][2]{};
 size_t id=0;int decision=-1;array<int8_t,16> issued6{};array<int8_t,24> issued7{},issued8{};
};
struct Pending {
 Row row{};Feature f{};seven::Heads h[2]{};size_t id=0;array<int8_t,16> s6{};array<int8_t,24> s7{};array<int8_t,12> s8{};
 eight::Feedback fdb[2][2]{};
};
struct Month {
 int id;Book books[9]{};StreamBook streams[7]{};seven::Memory m7[2][12]{};
 int64_t base[3]{-1,-1,-1},slots6[16][3],slots7[2][12][3],slots8[2][2][3];
 explicit Month(int m):id(m){for(auto&s:slots6)fill_n(s,3,-1);for(auto&m:slots7)for(auto&s:m)fill_n(s,3,-1);for(auto&m:slots8)for(auto&s:m)fill_n(s,3,-1);}
};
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

struct Plane {
 unique_ptr<Month> month=make_unique<Month>(0);eight::Engine e8[2][6]{};eight::Experts x8[2][2]{};
 deque<Pending> queue;size_t head=0,cursor=0,preview_size=0;
 deque<EvidencePacket> impulses;size_t expired_head=0,preview_impulses=0;
 uint64_t added=0,expired=0,stale=0,peak_impulses=0,issued_commits=0,preview_commits=0,late=0;int lastfill=-1,frontier=-1;
 Journal journal;bool preview=false;uint64_t commits=0,previews=0,matures=0,rewinds=0,maxpending=0;
 Month& bank(int64_t){return *month;}
 void base_select(Month&m,Row&z,double threshold){
  z.sel=0;if(z.p[1+z.base_side]<threshold)return;touch(m.base);
  for(auto&s:m.base)if(s<z.dt){if(z.t-z.dt>2000)s=z.dt+2000;else{z.sel=1;s=z.t+30000;}break;}
 }
 static void put(float*out,int k,Out o){out[4*k]=o.side;out[4*k+1]=o.score;out[4*k+2]=o.actual;out[4*k+3]=o.virt;}
 void stage6(Input&x,double threshold,float*out,Pending*pending=nullptr){
  auto&m=bank(x.row.dt);auto&z=x.row;base_select(m,z,threshold);
  for(int k=0;k<16;k++){Out a=k<9?fixed_step(m.books[k],m.slots6[k],z,policies[k]):stream_step(m.streams[k-9],m.slots6[k],z,x.f,k-9);put(out,k,a);if(pending)pending->s6[k]=a.side;}
 }
 void stage7(Input&x,float*out,Pending*pending=nullptr){
  auto&m=bank(x.row.dt);for(int md=0;md<2;md++)for(int k=0;k<12;k++){Out a=seven::policy_step(m.m7[md][k],m.slots7[md][k],x.row,x.h[md],x.par7[md],x.par7[1],seven::pol[k]);put(out,12*md+k,a);if(pending)pending->s7[12*md+k]=a.side;}
 }
 void stage8(Input&x,float*out,Pending*pending=nullptr){
  auto&m=bank(x.row.dt);int mo=aovl_source_month(x.row.dt)%12+1;auto&z=x.row;
  for(int md=0;md<2;md++){
   auto b=x.par8[md];auto o=out+48*md;
   for(int k=0;k<6;k++){auto a=eight::route_step(e8[md][k],z,x.p8[md],b[0],mo,k);put(o,k,a);if(pending)pending->s8[6*md+k]=a.side;}
   for(int k=0;k<2;k++){eight::Feedback f{};f.side=-1;auto a=eight::expert_step(x8[md][k],z,x.p8[md],x.geo,b,mo,k,f);put(o,6+k,a);if(pending)pending->fdb[md][k]=f;}
   for(int k=0;k<2;k++){double sc=x.robust[md][k];put(o,8+k,{b[0].side<0?-1:sc>0?1-b[0].side:b[0].side,b[0].side<0?0.f:float(sc),0,0});
    Out v=b[0];if(mo>1){double sc=x.score[md][k];v={-1,float(sc),0,0};if(sc>=x.threshold[md][k]){auto&s=m.slots8[md][k];touch(s);for(auto&slot:s)if(slot<z.dt){if(z.t-z.dt>2000)slot=z.dt+2000;else{v.side=int(x.side[md][k]);slot=z.t+30000;}break;}}}put(o,10+k,v);
   }
  }
 }
 template<class Label>void mature(int64_t t,int d,Label label){
  // Exact source-fill cutoff, even when the next quote is much later.
  touch(expired_head);
  while(expired_head<impulses.size()&&t-impulses[expired_head].i.fill>=adaptive_limit){
   apply_evidence(*month,e8,x8,impulses[expired_head++],t,-1);if(!active)expired++;
  }
  touch(head);
  while(head<queue.size()&&queue[head].row.t+32000<=t){
   auto&p=queue[head];Row r=p.row;
   // No unsettled source packet beyond the two-minute operational cap.
   if(t-r.t>=pending_limit){++head;if(!active)stale++;continue;}
   if(!label(p.id,r,d)){if(!active)late++;break;}
   ++head;
   if(r.valid){
    bool any=false;for(int k=3;k<16;k++)any|=p.s6[k]>=0;
    for(int md=0;md<2;md++){for(int k=5;k<12;k++)any|=p.s7[12*md+k]>=0;for(int k=4;k<6;k++)any|=p.s8[6*md+k]>=0;for(int k=0;k<2;k++)any|=p.fdb[md][k].side>=0;}
    if(any){auto e=evidence_packet(p,r,t);apply_evidence(*month,e8,x8,e,t,1);impulses.push_back(e);if(!active){added++;peak_impulses=max<uint64_t>(peak_impulses,impulses.size()-expired_head);}}
   }
   if(!active)matures++;
  }
 }
 // Reserve only admissions already issued at the original decision. Fill
 // latency can invalidate admission, but must never retrospectively improve it.
 static void reserve(int64_t(&slots)[3],const Row&r,bool issued){
  if(!issued)return;touch(slots);
  for(auto&slot:slots)if(slot<r.dt){slot=r.t-r.dt>2000?r.dt+2000:r.t+30000;return;}
  throw logic_error("issued specialist reservation conflict");
 }
 template<class Label>void commit(Input x,double th,Label label){
  mature(x.row.dt,x.decision,label);
  auto&m=*month;auto&r=x.row;bool valid=r.t-r.dt<=2000;
  if(r.p[1+r.base_side]>=th){ // Base consumes a reservation even if fill times out.
   if(x.issued6[0]>=0)reserve(m.base,r,true);
  }
  for(int k:{7,8,12,13,15})reserve(m.slots6[k],r,x.issued6[k]>=0);
  for(int md=0;md<2;md++){
   for(int k:{10,11})reserve(m.slots7[md][k],r,x.issued7[12*md+k]>=0);
   if(aovl_source_month(r.dt)%12+1>1)for(int k=0;k<2;k++)reserve(m.slots8[md][k],r,x.issued8[12*md+10+k]>=0);
  }
  Pending p{};p.row=r;p.f=x.f;copy_n(x.h,2,p.h);p.id=x.id;
  p.s6.fill(-1);p.s7.fill(-1);p.s8.fill(-1);for(auto&f:p.fdb)for(auto&a:f)a.side=-1;
  if(valid){
   p.s6=x.issued6;p.s7=x.issued7;for(int md=0;md<2;md++){
    for(int k=0;k<6;k++)p.s8[6*md+k]=x.issued8[12*md+k];
    auto f=eight::expert_advice(r,x.p8[md],x.geo,x.par8[md],aovl_source_month(r.dt)%12+1);
    for(int k=0;k<2;k++){p.fdb[md][k]=f;p.fdb[md][k].side=x.issued8[12*md+6+k];}
   }
  }
  queue.push_back(std::move(p));
  if(!active){commits++;issued_commits++;maxpending=max<uint64_t>(maxpending,queue.size()-head);}else preview_commits++;
 }
 template<class Probes,class Make,class Label>bool begin(int d,int64_t t,const Probes&ps,Make make,Label label,double th){
  if(preview)throw runtime_error("source transaction still open");
  if(lastfill>d||d<frontier-1){rewinds++;throw logic_error("V6-V8 forbidden historical query");}
  for(;cursor<ps.size();cursor++){
   auto&p=ps[cursor];if(p.fill<0||p.fill>=d)break;if(p.fill==lastfill)continue;lastfill=p.fill;commit(make(cursor),th,label);
  }
  // All complete events expire after their 32-second maturity. Compact only
  // the already-consumed prefix, not the market or opportunity population.
  while(head){queue.pop_front();--head;}
  while(expired_head){impulses.pop_front();--expired_head;}
  // One received-quote slack permits a one-tick backwards query without replay.
  preview_size=queue.size();preview_impulses=impulses.size();preview=true;active=&journal;previews++;
  int f=lastfill;for(size_t i=cursor;i<ps.size();i++){auto&p=ps[i];if(p.fill<0||p.fill>d)break;if(p.fill==f)continue;f=p.fill;commit(make(i),th,label);}
  mature(t,d,label);frontier=max(frontier,d);return true;
 }
 void end(){if(!preview)return;journal.restore();queue.resize(preview_size);impulses.resize(preview_impulses);active=nullptr;preview=false;}
 Plane()=default;
 Plane(const Plane&o):month(make_unique<Month>(*o.month)),queue(o.queue),head(o.head),cursor(o.cursor),preview_size(o.preview_size),impulses(o.impulses),expired_head(o.expired_head),preview_impulses(o.preview_impulses),added(o.added),expired(o.expired),stale(o.stale),peak_impulses(o.peak_impulses),issued_commits(o.issued_commits),preview_commits(o.preview_commits),late(o.late),lastfill(o.lastfill),frontier(o.frontier),commits(o.commits),previews(o.previews),matures(o.matures),rewinds(o.rewinds),maxpending(o.maxpending){
 if(o.preview)throw runtime_error("cannot clone provisional source transaction");
 memcpy(e8,o.e8,sizeof(e8));memcpy(x8,o.x8,sizeof(x8));
 }
 ~Plane(){end();}
};
struct PlaneHolder {
 unique_ptr<Plane> p;PlaneHolder()=default;PlaneHolder(const PlaneHolder&o):p(o.p?make_unique<Plane>(*o.p):nullptr){}
 PlaneHolder&operator=(const PlaneHolder&o){if(this!=&o)p=o.p?make_unique<Plane>(*o.p):nullptr;return *this;}
 explicit operator bool()const{return bool(p);}Plane*operator->(){return p.get();}const Plane*operator->()const{return p.get();}
 PlaneHolder&operator=(unique_ptr<Plane>x){p=move(x);return *this;}
};
} // namespace tl_event_policy
