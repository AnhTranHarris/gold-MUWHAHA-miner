#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <queue>
#include <vector>
struct Q{int64_t t;int32_t b,a;};
constexpr int A=13,L=3, W[4]={7000,14000,45000,180000};constexpr double mix[4]={.4,.3,.2,.1};constexpr int targets[6]={0,100,200,300,500,-1};
struct Rec{int64_t maturity;int group;float trend,mark;int age,cash,dt;bool known;};
struct Pending{int ord,id;bool corr;Rec rec;bool operator<(const Pending&b)const{return ord==b.ord?id>b.id:ord>b.ord;}};
struct Event{int j,i,h,commit;bool operator<(const Event&b)const{return j==b.j?i>b.i:j>b.j;}};
// P: 6 values per contract: expected worst cash, verified capture probability, coverage,
// expected crossing time conditional on observed crossing, crossing probability, mixture expected cash.
extern "C" void play(const Q*q,int N,const int*f,const int8_t*s,const int*off,const int*ord,const int*ref,const int*grp,const float*x,const float*trend,const int*age,const float*p,const float*rp,const int*req,const int*fo,const int*val,const uint8_t*k,const int*arr,const int*bf,const int*bv,const uint8_t*bk,const int*wit,const int*opt,const int*optv,const float*gate,int mode,int*outrow,int*outact,int*outreq,int*outfo,int*outval,uint8_t*outk,float*outcf,int*progress,int64_t*stats){
 std::priority_queue<Event> ev;std::priority_queue<Pending> pend;std::array<std::deque<Rec>,4> actual,corr;int seq=0;std::vector<int> anchor(N,-1);for(int i=0;i<N;i++){outrow[i]=outact[i]=-1;// fallback absolute request initialized by caller
 for(int l=0;l<L;l++){outfo[i*L+l]=bf[i*L+l];outval[i*L+l]=bv[i*L+l];outk[i*L+l]=bk[i*L+l];}if(off[i]<off[i+1])ev.push({ord[off[i]],i,off[i],-1});}
 auto finalize=[&](int i,int h){if(h<0)return;int g=grp[h],j=ord[h],z=outfo[i*L];bool ok=outk[i*L];int cv=outval[i*L];Rec a{0,g,trend[h],x[h*96],age[h],cv,ok?int(q[z].t-q[j].t):30000,ok};if(ok||wit[i]>=0)pend.push({ok?z:wit[i],seq++,false,a});if(ok&&wit[i]>=0&&opt[i]>=j&&optv[i]>std::max(0,cv)){a.cash=optv[i];a.dt=q[opt[i]].t-q[j].t;a.known=true;pend.push({wit[i],seq++,true,a});}};
 while(!ev.empty()){
 auto z=ev.top();ev.pop();int i=z.i,h=z.h,j=z.j,g=grp[h],role=g%2;float mark=x[h*96];int64_t now=q[j].t;bool refdue=ref[i]>0&&j>=f[i]+ref[i];if(anchor[i]<0)anchor[i]=h;
 while(!pend.empty()&&pend.top().ord<j){auto a=pend.top();pend.pop();a.rec.maturity=q[a.ord].t;(a.corr?corr:actual)[a.rec.group].push_back(a.rec);stats[a.corr?1:0]++;}
 for(auto*book:{&actual[g],&corr[g]})while(!book->empty()&&now-book->front().maturity>180000)book->pop_front();
 int best=-1;float bestv=-1e9,bestp=0;float th=gate[role*2],minp=gate[role*2+1];
 // Profit engine starts only after executable mark reaches 0.50. Recovery engine is independent.
 bool can=(role?mark>=.5f:mark<=0)&&th<1e5;
 if(z.commit>=0&&!role)can=false;
 if(can){for(int ac=1;ac<A;ac++){
 int v=targets[(ac-1)%6],tar=v==-1?int(std::lround(mark*100))+25:v;int horizon=std::min(26500-age[h],ac<=6?2000:30000);
 if(tar<=mark*100+10||horizon<100)continue;
 if(role){if(v<200)continue;}else{if(ac>6||!(v==0||v==-1||v==100))continue;}
 if(z.commit>=0){int prev=targets[(z.commit-1)%6];if(tar<=prev+10)continue;}
 const float* a=p+(h*A+ac)*6;const float* im=p+h*A*6;float pr=a[1];if(a[2]<.94f)continue;
 // Mixture cash prediction competes against direct conditional cash. No reliance on future observed outcome.
 float mean=(mode==0?a[0]:.55f*a[0]+.45f*a[5]);float gain=mean-im[0];if(z.commit<0&&!refdue)gain=std::min(gain,mean-rp[h]);
 if(mode>=2){double adj=0,bonus=0;for(int w=0;w<4;w++){double sw=0,sy=0,cw=0,cy=0;for(int b=0;b<2;b++){if(b&&mode==2)continue;auto& book=b?corr[g]:actual[g];for(auto it=book.rbegin();it!=book.rend();++it){if(now-it->maturity>W[w])break;if(!it->known)continue;double wt=std::exp(-std::abs(it->mark-mark))*(it->trend==trend[h]?1.:.25)*std::exp(-std::abs(it->age-age[h])/5000.);bool hit=it->cash>=tar&&it->dt>=0&&it->dt<=horizon;if(b){cw+=wt;cy+=wt*hit;}else{sw+=wt;sy+=wt*hit;}}}if(sw){adj+=mix[w]*(sy-pr*sw)/(sw+12);stats[2]++;}if(cw){bonus+=mix[w]*.15*cy/(cw+12);stats[3]++;}}
 pr=std::clamp(float(pr+adj),0.f,1.f);gain+=bonus;
 }
 // Conditional observed arrival time is used for an explicit late-arrival penalty, not as a clock to force exit.
 if(mode>0)gain-=.05f*std::clamp(a[3]/std::max(100,horizon),0.f,2.f);
 if(pr>=minp&&gain>=th&&gain>bestv){bestv=gain;best=ac;bestp=pr;}
 }}
 if(best>=0){int r=req[h*A+best];outrow[i]=h;outact[i]=best;outreq[i]=r;outcf[i]=bestp;for(int l=0;l<L;l++){int u=(h*A+best)*L+l;outfo[i*L+l]=fo[u];outval[i*L+l]=val[u];outk[i*L+l]=k[u];}if(z.commit>=0)progress[i]++;
 if(role&&r>j&&arr[h*A+best]>=0){int nh=std::lower_bound(ord+off[i],ord+off[i+1],r)-ord;if(nh<off[i+1]&&ord[nh]==r){ev.push({r,i,nh,best});continue;}}
 finalize(i,h);continue;}
 if(z.commit>=0){finalize(i,outrow[i]);continue;}
 if(refdue||h+1>=off[i+1]){finalize(i,anchor[i]);continue;}ev.push({ord[h+1],i,h+1,-1});
 }
}
