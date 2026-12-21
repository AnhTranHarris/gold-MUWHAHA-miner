// Cooperative V12/V13 policy and teaching; all normal inference callbacks direct.
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <deque>
#include <map>
#include <unordered_map>
#include <limits>
#include <stdexcept>
#include <cstdio>
#include <vector>
using L=int64_t;using I=int32_t;using F=float;
extern "C" void* v12_stream_new();
extern "C" void v12_stream_free(void*);
extern "C" int v12_stream_observe_finite(void*,L,L,int,int,const F*,const I*,int);
extern "C" int v12_stream_decide(void*,L,int,int,F,F);
extern "C" size_t v12_stream_stat(void*,int);
extern "C" void* v13_finite_batch_new();
extern "C" void v13_finite_batch_free(void*);
extern "C" int v13_finite_batch_step(void*,L,L,int,int,int,const F*,const I*,const double*,const double*,I*);
extern "C" int v13_finite_batch_mature(void*,int,int,int,int);
extern "C" size_t v13_finite_batch_stat(void*,int);
namespace {
struct Param{const void*p;size_t n;int k;};
std::map<int,Param> bank;
template<class T>const T* get(int id,size_t n,int k){auto&v=bank.at(id);if(v.n!=n||v.k!=k)throw std::logic_error("parameter shape");return static_cast<const T*>(v.p);}
const F* fp(int id,size_t n){return get<F>(id,n,0);}
const double* dp(int id,size_t n){return get<double>(id,n,1);}
using Gemv=void(*)(int,int,L,L,F,const F*,L,const F*,L,F,F*,L);
using Dot=F(*)(L,const F*,L,const F*,L);
Gemv gemv=nullptr;Dot dot=nullptr;
void mat(const F*x,int n,int m,const F*w,F*out){if(m==1){*out=dot(n,x,1,w,1);return;}gemv(101,112,n,m,1,w,m,x,1,0,out,1);}
template<class T>T clamp(T x,T a,T b){return std::min(b,std::max(a,x));}
float clip(float x){return clamp(x,0.f,1.f);}
const double qnan=std::numeric_limits<double>::quiet_NaN();
uint64_t work[20]{};bool bound=false;
int family=-1;
void authorize(int m){if(m<1||m>9||!bound)throw std::logic_error("model family");if(family<0)family=m;else if(family!=m)throw std::logic_error("family transition not authorized");}
struct Ticket12{L dt,t;int g,d,teacher=-1;int side[2]={-1,-1};F p[2][2]{};I y[3]{};int owed=0;};
std::unordered_map<int,Ticket12> tickets;
struct R62{void*book=nullptr;std::deque<int> pending,late;L last=-1;};
R62 r62[2];int last12=-1;const double* publication=nullptr;L pub_meta[4]={-1,-1,-1,-1};
void consume(R62&b,int m,int id,L dt){auto it=tickets.find(id);if(it==tickets.end())throw std::logic_error("R62 missing ticket");auto&r=it->second;
 if(r.teacher<0||r.side[m]<0)throw std::logic_error("R62 teacher unavailable");
 int a=v12_stream_observe_finite(b.book,dt,r.t,r.g,r.side[m],r.p[m],r.y+1,r.y[0]);if(a!=1&&a!=2)throw std::logic_error("R62 evidence");++work[8];if(a==2)++work[9];
 if(--r.owed==0)tickets.erase(it);
}
int choose62(int m,int g,L dt,int d,int base,F score,F threshold,Ticket12&r,const double*x){
 auto&b=r62[m];if(!b.book)b.book=v12_stream_new();if(!b.book||dt<b.last)throw std::logic_error("R62 chronology");
 for(size_t n=b.late.size();n--;){int id=b.late.front();b.late.pop_front();auto&z=tickets.at(id);if(z.teacher>=0&&z.teacher<=d)consume(b,m,id,dt);else b.late.push_back(id);}
 while(!b.pending.empty()){int id=b.pending.front();auto&z=tickets.at(id);if(z.t+32000>dt)break;b.pending.pop_front();if(z.teacher>=0&&z.teacher<=d)consume(b,m,id,dt);else{b.late.push_back(id);++work[10];}}
 if(!b.late.empty()&&dt-tickets.at(b.late.front()).t>120000)throw std::logic_error("R62 overdue");
 int s=v12_stream_decide(b.book,dt,g,base,score,threshold);if(s<0||s>1)throw std::logic_error("R62 route");
 r.side[m]=s;r.p[m][0]=F(x[574+34*m]);r.p[m][1]=F(x[575+34*m]);++r.owed;b.pending.push_back(d);b.last=dt;++work[7];return s;
}
int form(int mask,int s){int z=(mask>>(3*s))&7;return (z&1)?0:(z&2)?1:(z&4)?2:3;}
void basis13(const F*x,int mask,int s,F*z){
 F a[52];std::copy_n(x,52,a);if(s){for(int h=0;h<4;h++){int j=h*8;std::swap(a[j],a[j+1]);std::swap(a[j+2],a[j+3]);a[j+2]=-a[j+2];a[j+3]=-a[j+3];std::swap(a[j+6],a[j+7]);}for(int h=0;h<3;h++){int j=32+h*4;std::swap(a[j],a[j+1]);a[j]=-a[j];a[j+1]=-a[j+1];}std::swap(a[46],a[47]);std::swap(a[48],a[49]);}
 *z++=1;for(int i=0;i<52;i++){a[i]=std::tanh(a[i]);*z++=a[i];}
 for(int j:{0,1,8,9,16,17,24,25,32,33,36,37,44,45,46,47,48,49})*z++=a[j]*a[j];
 for(int j=0;j<4;j++)*z++=float(j==form(mask,s));
 for(int j=0;j<4;j++)*z++=a[8*j]*a[8*j+2+s];
 *z++=a[48]*a[0];*z++=a[49]*a[8];*z++=a[44]*a[45];*z++=a[32]*a[36];*z++=a[33]*a[37];*z++=a[46]*a[48];*z++=a[47]*a[49];
}
F quality(const F*x){return .58f*clip(x[0])+.20f*clip(x[1])+.22f*(.5f+.5f*std::tanh(x[2]));}
struct Ticket13{L dt,t;int pop,mask;bool taught=false;};
std::unordered_map<int,Ticket13> pending13;void* b13=nullptr;int last13=-1;
void target13(const I*y,int s,double*z){int v=y[1+s],u=y[2-s];z[0]=v>0;z[1]=v>20;z[2]=F(std::asinh(v/100.));z[3]=F((v>0)-(u>0));z[4]=F(std::tanh((double(v)-u)/100.));}
}
extern "C" int late_put(int id,int k,const void*p,int n){if(bound||!p||n<1||k<0||k>1||bank.count(id))return 0;bank.emplace(id,Param{p,size_t(n),k});return 1;}
extern "C" int late_bind(void*g,void*d){if(bound||!g||!d)return 0;gemv=reinterpret_cast<Gemv>(g);dot=reinterpret_cast<Dot>(d);bound=true;return 1;}
#define START try{
#define END }catch(const std::exception&e){++work[19];std::fprintf(stderr,"NATIVE_LATE_ERROR %s: %s\n",__func__,e.what());return 0;}catch(...){++work[19];return 0;}
extern "C" int late_v12_policy(int m,int g,L dt,L t,int d,int f,const double*x,const I*p,I*out){
 START authorize(m);if(g<0||g>3||f!=d+1||d<=last12||t<dt||!x||!p||!out)throw std::logic_error("V12 identity");last12=d;
 Ticket12 r{dt,t,g,d};
 for(int mode=0;mode<2;mode++){int base=p[mode?8:5];auto o=out+14*mode;std::fill_n(o,14,base);if(base<0)continue;if(base>1)throw std::logic_error("V12 side");F sc[4],ps[3];for(int k=0;k<4;k++)sc[k]=F(x[570+34*mode+k]);for(int k=0;k<3;k++)ps[k]=F(x[628+k]);
  if(m>=2)o[13]=sc[0]>0;
  if(m>=3){const F*cal=fp(100+mode*10+m,5*16);const F*path=fp(200+mode*10+m,3*16);
   auto apply=[&](const F*tab,const F*a,int n){int idx=int(tab[4*g+2*base]);if(idx<0||idx>=n)throw std::logic_error("V12 calibration");return a[idx]*(1-2*base)>tab[4*g+2*base+1]?1-base:base;};
   for(int k=0;k<5;k++)o[1+k]=apply(cal+16*k,sc,4);
   const F*tb=cal+4*16+4*g+2*base;o[6]=choose62(mode,g,dt,d,base,sc[int(tb[0])],tb[1],r,x);
   for(int k=0;k<3;k++)o[7+k]=apply(path+16*k,ps,3);
   o[10]=-3; // no causally authorized prior-family peer table in this pinned run.
  }
  if(m>=2){o[11]=-3;o[12]=m<=2?base:-3;}
 }
 if(r.owed)tickets.emplace(d,r);
 publication=x;pub_meta[0]=d;pub_meta[1]=dt;pub_meta[2]=g;pub_meta[3]=t;
 ++work[0];work[11]=std::max<uint64_t>(work[11],tickets.size());return 1;
 END
}
extern "C" const double* late_v12_current(int d,L*meta){if(!publication||d!=pub_meta[0])return nullptr;std::copy_n(pub_meta,4,meta);return publication;}
extern "C" int late_v12_teach(int m,int g,L dt,L t,int d,int teacher,const double*x,const I*p,const I*o,const I*y,double*z){
 START authorize(m);if(d>last12||teacher<=d||!p||!y||!z)throw std::logic_error("V12 teacher identity");auto it=tickets.find(d);if(it!=tickets.end()){auto&r=it->second;if(r.teacher>=0||r.dt!=dt||r.t!=t||r.g!=g)throw std::logic_error("R62 teacher identity");r.teacher=teacher;std::copy_n(y,3,r.y);}
 std::fill_n(z,46,qnan);bool strict=y[0]>0,exclusive=strict&&((y[1]>0)!=(y[2]>0));z[0]=strict;z[1]=exclusive;
 for(int mode=0;mode<2;mode++){int i=30+8*mode;z[i]=z[i+1]=z[i+5]=0;}
 if(strict){for(int s=0;s<2;s++){int v=y[1+s],u=y[2-s];double*a=z+2+5*s;const I*l=y+3+6*s;const I*other=y+3+6*(1-s);a[0]=v>0;a[1]=F(std::asinh(v/100.));a[2]=v>20;a[3]=(v>0)-(u>0);a[4]=F(std::tanh((double(v)-u)/100.));a=z+12+8*s;a[0]=v>0;a[1]=v>0&&u<=0;a[2]=F(std::asinh(v/100.));a[3]=F(std::exp(-l[0]/5000.)*(l[0]<=30000));a[4]=F(std::exp(-l[1]/7000.)*(l[1]<=30000));a[5]=l[0]<other[0]&&l[0]<=30000;a[6]=F(std::tanh(l[2]/100.));a[7]=F(l[5]/30000.);if(exclusive)z[28+s]=v>0;}
 for(int mode=0;mode<2;mode++){int base=p[mode?8:5];if(base<0)continue;int i=30+8*mode,v=y[1+base];z[i+base]=1;z[i+2]=v>0;z[i+3]=F(std::asinh(v/100.));z[i+4]=v>20;if(std::max(y[1],y[2])>0&&y[1]!=y[2]){z[i+5]=1;z[i+6]=y[1]>y[2];z[i+7]=y[2]>y[1];}}
 }
 ++work[1];return 1;
 END
}
extern "C" int late_v13_static(int m,int pop,int mask,const F*x,double*out){
 START authorize(m);F z[2][86];for(int s=0;s<2;s++)basis13(x,mask,s,z[s]);std::copy_n(x,52,out);for(int s=0;s<2;s++)std::copy_n(z[s],86,out+52+86*s);
 for(int mode=0;mode<2;mode++){auto o=out+224+20*mode;if(m==1){std::fill_n(o,20,0.);continue;}for(int s=0;s<2;s++){int b=1000+100*m+20*mode+10*s;F a[5],l[5],ac[3],v,n,c,pr[2];mat(z[s],86,5,fp(b,86*5),a);std::copy_n(a,5,l);int f=form(mask,s);if(f<3){mat(z[s],86,5,fp(b+1,3*86*5)+f*86*5,l);for(int j=0;j<5;j++)l[j]=.45f*a[j]+.55f*l[j];}mat(z[s],86,3,fp(b+2,86*3),ac);mat(z[s],86,1,fp(b+3,86),&v);mat(z[s],86,1,fp(b+4,86),&n);mat(z[s],86,1,fp(b+5,86),&c);v=clip(v);c=clip(c);F scale=.65f+.35f*c;F q=quality(l),dual=(.82f*q+.14f*quality(ac)+.04f*v)*scale;
 auto p=o+8*s;p[0]=quality(a)*scale;p[1]=q*scale;p[2]=dual;p[3]=(.90f*q+.10f*(.5f+.5f*std::tanh(n)))*scale;p[4]=clip(l[0]);p[5]=l[2];p[6]=c;p[7]=n;
 mat(z[s],86,2,fp(b+6,86*2),pr);F rank=clip(.5f+.5f*pr[0])*.65f+.35f*clip(pr[1]);o[16+2*s]=pop==2?dual:0.;o[17+2*s]=pop==2?.90f*dual+.10f*rank:0.;
 }}
 ++work[2];return 1;
 END
}
extern "C" int late_v13_policy(int m,int pop,int mask,L dt,L t,int d,int f,const double*x,const I*p,I*out){
 START authorize(m);if(f!=d+1||d<=last13||t<dt||pending13.count(d))throw std::logic_error("V13 identity");last13=d;
 if(m<=2){for(int s=0;s<2;s++)std::fill_n(out+11*s,11,p[s]);}else{if(!b13)b13=v13_finite_batch_new();F v[264]{};for(int i=224;i<264;i++)v[i]=F(x[i]);if(!b13||!v13_finite_batch_step(b13,dt,t,f,pop,mask,v,p,dp(300+m,32),dp(400+m,36),out))throw std::logic_error("V13 finite policy");}
 pending13.emplace(d,Ticket13{dt,t,pop,mask});++work[3];work[12]=std::max<uint64_t>(work[12],pending13.size());return 1;
 END
}
extern "C" int late_v13_teach(int m,int pop,int mask,L dt,L t,int d,int teacher,const double*x,const I*o,const I*y,const I*near,double*z){
 START authorize(m);auto it=pending13.find(d);if(it==pending13.end()||teacher<=d||it->second.dt!=dt||it->second.t!=t||it->second.pop!=pop||it->second.mask!=mask)throw std::logic_error("V13 teacher identity");
 if(!it->second.taught){if(m>=3&&(!b13||!v13_finite_batch_mature(b13,d+1,y[0],y[1],y[2])))throw std::logic_error("V13 mature");it->second.taught=true;++work[5];}else pending13.erase(it);
 std::fill_n(z,44,qnan);bool strict=y[0]>0,isnew=pop==2;z[0]=strict;z[1]=isnew;double target[2][5];for(int s=0;s<2;s++){target13(y,s,target[s]);int i=2+9*s;bool eligible=isnew&&((mask>>(3*s))&7);z[i]=strict&&eligible;z[i+1]=eligible;if(strict&&eligible){std::copy_n(target[s],5,z+i+2);int ct=0,wins=0,n=-1000000;for(int k=0;k<4;k++)if(near[2*k+s]>-1000000){++ct;wins+=y[1+s]>near[2*k+s];n=std::max(n,near[2*k+s]);}if(ct){z[i+7]=std::tanh((double(y[1+s])-n)/100.);z[i+8]=double(wins)/ct;}}}
 for(int mode=0;mode<2;mode++){int sel=o[11*mode+3];for(int s=0;s<2;s++){int i=20+12*mode+6*s;bool ae=strict&&sel==s,ve=strict&&sel>=0&&std::max(y[1],y[2])>0&&y[1]!=y[2];z[i]=ae;z[i+4]=ve;if(ae)std::copy_n(target[s],3,z+i+1);if(ve)z[i+5]=(y[2]>y[1])==s;}}
 ++work[4];return 1;
 END
}
extern "C" uint64_t late_stat(int k){if(k==13)return tickets.size();if(k==14)return pending13.size();if(k==15)return r62[0].late.size()+r62[1].late.size();return k>=0&&k<20?work[k]:0;}
extern "C" uint64_t late_book(int kind,int k){if(kind==0){size_t s=0;for(auto&r:r62)if(r.book)s+=v12_stream_stat(r.book,k);return s;}return b13?v13_finite_batch_stat(b13,k):0;}
extern "C" void late_close(){for(auto&r:r62){if(r.book)v12_stream_free(r.book);r.book=nullptr;}if(b13)v13_finite_batch_free(b13);b13=nullptr;}

// V16: use the identical resident capacity policy, but move each 90-second
// counterfactual branch forward on receipt of a new offer. Future labels are
// never read; a compact delta is attached to the new offer and settled once
// its true teacher arrives. Only the 22 authorized scalar results survive
// branch closure until the inherited final authorization.
namespace {
using Slots=std::array<L,3>;
using Step16=int(*)(L*,L*,L*,L,L,const I*,const int8_t*,const F*,const double*,const uint8_t*,I*,F*);
Step16 step16=nullptr;
struct ModeBranch{
 Slots fy{},fn{},py{},pn{};bool f=false,p=false;
 // integer-cent, count and win label contributions (no historical scores).
 std::array<int64_t,4> a{},b{};int fst=-1,pst=-1,chosen=-1;
};
struct Anchor{L dt;ModeBranch m[2];size_t owed=0;bool label=false;};
std::map<int,Anchor> anchors;
std::vector<int> active;
struct Delta{int anchor;int8_t fs[2]{},side[2]{},yes[2]{-1,-1},no[2]{-1,-1};};
static_assert(sizeof(Delta)<=16);
std::unordered_map<int,std::vector<Delta>> deltas;
std::array<L,96> slots16;
std::array<L,6> fixed16,pc16;
struct Current16{L meta[4];F x[790];I raw[2],mask[2],out[32];int8_t p[2];L pre[12];F branch[28];} current16{};
int last16=-1,lastlabel16=-1;
uint64_t work16[16]{},live_delta=0;
int free_slot(const Slots&s,L t){for(int j=0;j<3;j++)if(s[j]<t)return j;return -1;}
int state(const Slots&s,L t){int n=0;L r=INT64_MAX;for(auto v:s){if(v<t)n++;else r=std::min(r,v-t);}return n==0?-1:n==3?6:(n-1)*3+(r<5000?0:r<15000?1:2);}
int offer16(int md,int st,const Current16&r,const double*th){if(r.p[md]>=0)return r.p[md];int s=-1;double best=0;for(int a=0;a<2;a++)if(r.mask[a]){double v=r.branch[14*md+2*st+a]-th[a];if(v>best){best=v;s=a;}}return s;}
const uint8_t* fb16[10]{};
double bthreshold(int m,int md,int s){return fb16[m][16*md+9]?std::numeric_limits<double>::infinity():dp(500+m,64)[32*md+18+s];}
void settle(std::array<int64_t,4>&a,int sign,int side,const I*y){if(!sign)return;int v=y[0],g=y[1+side];a[0]+=int64_t(sign)*(v?g:0);a[1]+=sign*(v&&g>0);a[2]+=sign;a[3]+=sign*!v;}
bool any(const Anchor&a){return a.m[0].f||a.m[0].p||a.m[1].f||a.m[1].p;}
void advance_branches(int m,int d,L dt,L t,const Current16&r){
 auto&pending=deltas[d];size_t dest=0;
 for(int id:active){auto& a=anchors.at(id);if(dt>a.dt+90000){++work16[5];continue;}Delta delta{};delta.anchor=id;bool differs=false;
  for(int md=0;md<2;md++){auto&b=a.m[md];int base=r.p[md];double th[2]={bthreshold(m,md,0),bthreshold(m,md,1)};
   if(b.f&&base>=0){int i=free_slot(b.fy,dt),j=free_slot(b.fn,dt);if(i>=0)b.fy[i]=t+30000;if(j>=0)b.fn[j]=t+30000;int sign=(j>=0)-(i>=0);delta.fs[md]=sign;delta.side[md]=base;differs|=sign!=0;if(b.fy==b.fn){b.f=false;++work16[6];}}
   if(b.p&&t-dt<=2000){for(int u=0;u<2;u++){auto&rs=u?b.pn:b.py;int j=free_slot(rs,dt);if(j<0)continue;int s=offer16(md,state(rs,dt),r,th);if(s<0)continue;rs[j]=t+30000;(u?delta.no[md]:delta.yes[md])=s;}
    if(delta.yes[md]==delta.no[md])delta.yes[md]=delta.no[md]=-1;
    differs|=delta.yes[md]>=0||delta.no[md]>=0;
    if(b.py==b.pn){b.p=false;++work16[6];}
   }
  }
  if(differs){pending.push_back(delta);++a.owed;++work16[3];++live_delta;}
  if(any(a))active[dest++]=id;else ++work16[5];
  ++work16[4];
 }
 active.resize(dest);if(pending.empty())deltas.erase(d);
}
void new_branch(int m,int d,L dt,L t,const Current16&r){
 Anchor a{};a.dt=dt;
 for(int md=0;md<2;md++){auto&b=a.m[md];std::copy_n(r.pre+3*md,3,b.fy.begin());b.fn=b.fy;std::copy_n(r.pre+6+3*md,3,b.py.begin());b.pn=b.py;int fi=free_slot(b.fy,dt),pi=free_slot(b.py,dt);b.fst=state(b.fy,dt);b.pst=state(b.py,dt);b.f=r.p[md]<0&&fi>=0&&t-dt<=2000;b.p=pi>=0&&t-dt<=2000;double th[2]={bthreshold(m,md,0),bthreshold(m,md,1)};if(b.f)b.fy[fi]=t+30000;if(b.p){b.py[pi]=t+30000;b.chosen=offer16(md,b.pst,r,th);}}
 if(any(a))active.push_back(d);anchors.emplace(d,a);work16[7]=std::max<uint64_t>(work16[7],anchors.size());work16[8]=std::max<uint64_t>(work16[8],active.size());
}
}
extern "C" int late_v16_bind(void*fn,int m,const uint8_t*fb){if(m<1||m>9||!fn||!fb||fb16[m])return 0;step16=reinterpret_cast<Step16>(fn);fb16[m]=fb;slots16.fill(-1);fixed16.fill(-1);pc16.fill(-1);return 1;}
extern "C" int late_v16_policy(int m,int d,L dt,L t,const I*mask,const I*p,const double*x,I*out){
 START authorize(m);if(!step16||!fb16[m]||d<=last16||t<dt||!mask||!p||!x||!out)throw std::logic_error("V16 source identity");if((mask[0]|mask[1])==0)throw std::logic_error("V16 empty source mask");
 auto&r=current16;r.meta[0]=d;r.meta[1]=dt;r.meta[2]=t;r.meta[3]=m;
 for(int s=0;s<2;s++){if(mask[s]<0||mask[s]>511||p[s]<-1||p[s]>1)throw std::logic_error("V16 mask/parent");r.raw[s]=mask[s];int v=mask[s]&255;r.mask[s]=v>=128?v-256:v;r.p[s]=p[s];}
 for(int k=0;k<790;k++)r.x[k]=F(x[k]);std::copy(fixed16.begin(),fixed16.end(),r.pre);std::copy(pc16.begin(),pc16.end(),r.pre+6);
 if(!step16(slots16.data(),fixed16.data(),pc16.data(),dt,t,r.mask,r.p,r.x,dp(500+m,64),fb16[m],r.out,r.branch))throw std::logic_error("V16 resident step");
 advance_branches(m,d,dt,t,r);new_branch(m,d,dt,t,r);std::copy_n(r.out,32,out);last16=d;++work16[0];
 work16[9]=std::max<uint64_t>(work16[9],live_delta);
 return 1;
 END
}
extern "C" int late_v16_current(L*meta,const void**v){if(last16<0||!meta||!v)return 0;std::copy_n(current16.meta,4,meta);v[0]=current16.x;v[1]=current16.raw;v[2]=current16.mask;v[3]=current16.p;v[4]=current16.out;v[5]=current16.pre;return 1;}
extern "C" int late_v16_teach(int m,int d,int kind,const I*y,double*z){
 START authorize(m);auto it=anchors.find(d);if(it==anchors.end()||!y||!z||kind<0||kind>1)throw std::logic_error("V16 teacher identity");auto&a=it->second;
 if(!kind){if(a.label||d<=lastlabel16)throw std::logic_error("V16 reversed teacher");lastlabel16=d;a.label=true;auto q=deltas.find(d);if(q!=deltas.end()){for(const auto&e:q->second){auto&b=anchors.at(e.anchor);if(!b.owed)throw std::logic_error("V16 contribution identity");for(int md=0;md<2;md++){auto&m=b.m[md];settle(m.a,e.fs[md],e.side[md],y);if(e.yes[md]>=0)settle(m.b,-1,e.yes[md],y);if(e.no[md]>=0)settle(m.b,1,e.no[md],y);}--b.owed;--live_delta;}deltas.erase(q);}++work16[1];return 1;}
 if(!a.label||a.owed)throw std::logic_error("V16 counterfactual premature witness");for(int md=0;md<2;md++){auto&b=a.m[md];auto o=z+11*md;for(int k=0;k<4;k++){o[k]=double(F(b.a[k]));o[5+k]=double(F(b.b[k]));}o[4]=b.fst;o[9]=b.pst;o[10]=b.chosen;}
 // If no subsequent offer advanced the branch closure, remove the already
 // authorized branch now. No old feature/label rows survive this point.
 active.erase(std::remove(active.begin(),active.end(),d),active.end());anchors.erase(it);++work16[2];return 1;
 END
}
extern "C" uint64_t late_v16_stat(int k){if(k==10)return anchors.size();if(k==11)return active.size();if(k==12){size_t n=0;for(auto&v:deltas)n+=v.second.size();return n;}if(k==13)return sizeof(Delta);return k>=0&&k<16?work16[k]:0;}
