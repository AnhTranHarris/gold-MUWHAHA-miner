#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <queue>
#include <vector>
struct Q {int64_t t; int32_t b,a;};
constexpr int K=5,H=7,C=2,L=3,A=1+K*H*C,cut=26500;
constexpr int targets[K]={0,100,200,300,500}, horizons[H]={250,500,1000,2000,5000,10000,30000}, cushion[C]={0,15}, delays[L]={0,250,1000};
constexpr int windows[4]={7000,14000,45000,180000};
int cash(const Q*q,int f,int j,int s){return -(s?q[f].b-q[j].a-2:q[j].b-q[f].a-2);}
int lb(const Q*q,int l,int e,int64_t t){return std::lower_bound(q+l,q+e,t,[](const Q&x,int64_t t){return x.t<t;})-q;}
int fill(const Q*q,int f,int e,int r,int delay){int64_t t=r>=0?q[r].t:q[f].t-r-1;int st=r>=0?r+1:lb(q,f+1,e+1,t+1);return lb(q,st,e+1,t+delay);}
int act(int k,int c,int h){return 1+(k*C+c)*H+h;}
// Separate observed first crossing, known/censored absence, verified capture, terminal cash, and execution.
extern "C" void surface(const Q*q,int n,const int*f,const int8_t*s,int N,const int*off,const int*ord,const int*recorded,const double*travel,const double*sq,const int*start,int*req,int*fo,int*val,uint8_t*known,uint8_t*cross,uint8_t*obs,uint8_t*hit,float*geo){
 for(int i=0;i<N;i++){
 int a=f[i],e=a;int64_t t0=q[a].t;while(e+1<n&&q[e+1].t-t0<30000&&q[e+1].t-q[e].t<=2000)++e;
 int end=recorded?std::min(e,recorded[i]):e; if(end<a)continue;
 bool full=(e+1<n&&q[e+1].t-t0>=30000&&q[e+1].t-q[e].t<=2000);
 for(int h=off[i];h<off[i+1];h++){
 int j=ord[h];if(j>end)continue;int64_t now=q[j].t;int age=int(now-t0);int sign=s[i]?-1:1;
 for(int w=0;w<4;w++){int l=std::max(start[j],lb(q,0,j+1,now-windows[w]));double d=sign*.005*(double(q[j].b)+q[j].a-q[l].b-q[l].a),p=travel[j]-travel[l],v=sq[j]-sq[l];float*g=geo+20*h+5*w;g[0]=d;g[1]=d/std::max(.01,p);g[2]=p;g[3]=std::sqrt(std::max(0.,v));g[4]=double(now-q[l].t)/windows[w];}
 int first[K][C];for(auto& r:first)for(auto& x:r)x=-1;
 for(int u=j;u<=end&&q[u].t-t0<cut;u++){int v=cash(q,a,u,s[i]);for(int k=0;k<K;k++)for(int c=0;c<C;c++)if(first[k][c]<0&&v>=targets[k]+cushion[c])first[k][c]=u;}
 for(int ac=0;ac<A;ac++){
 int ix=h*A+ac,r=j,due=age,cap=30000,tar=0;bool hitcross=false;
 if(ac){int k=(ac-1)/(C*H),c=((ac-1)/H)%C,b=(ac-1)%H;tar=targets[k];due=std::min(cut,age+horizons[b]);cap=b==H-1?30000:std::min(30000,age+horizons[b]+1);r=-due-1;int u=first[k][c];if(u>=0&&q[u].t-t0<due){r=u;hitcross=true;}cross[ix]=hitcross;obs[ix]=hitcross || (recorded ? q[end].t-t0>=due : (full||q[end].t-t0>=due));}
 req[ix]=r;
 for(int l=0;l<L;l++){int u=fill(q,a,end,r,delays[l]);int z=ix*L+l;fo[z]=u<=end?u:-1;if(u<=end){known[z]=1;val[z]=cash(q,a,u,s[i]);hit[z]=ac&&hitcross&&val[z]>=tar&&q[u].t-t0<cap;}}
 }
 }
 }
}
struct Event{int j,i,h,commit;bool operator<(const Event&b)const{return j==b.j?i>b.i:j>b.j;}};
struct Rec{int group,action,mark,age,trend,cash,dt;float success;int64_t t;};
struct Pending{int j,id;bool corr;Rec a;bool operator<(const Pending&b)const{return j==b.j?id>b.id:j>b.j;}};
// prediction: worst cash, robust verified target probability, observed crossing probability, coverage, conditional loss shortfall.
extern "C" void play(const Q*q,int N,const int*f,const int*off,const int*ord,const int*ref,const int*grp,const float*x,const float*trend,const int*age,const float*p,const float*rp,const int*req,const int*fo,const int*val,const uint8_t*known,const uint8_t*cross,const uint8_t*hit,const int*bf,const int*bv,const uint8_t*bk,const int*wit,const float*gate,int mode,int*outrow,int*outact,int*outreq,int*outfo,int*outval,uint8_t*outk,float*outconf,int*prog,int64_t*stats){
 std::priority_queue<Event> ev;std::priority_queue<Pending> pend;std::array<std::deque<Rec>,4> actual,correct;int seq=0;
 for(int i=0;i<N;i++)if(off[i]<off[i+1])ev.push({ord[off[i]],i,off[i],-1});
 auto final=[&](int i,int h){if(h<0||mode<2||mode==4)return;int g=grp[h],ac=outact[i],mark=int(std::lround(x[h*96]*100)),j=ord[h];bool ok=true;int v=100000000,mat=0;for(int l=0;l<L;l++){ok&=outk[i*L+l];v=std::min(v,outval[i*L+l]);mat=std::max(mat,outfo[i*L+l]);}
 // include fallback in separate terminal capture record; never confuse with action-specific successes.
 if(ok&&mat>=j){float success=ac>0; if(ac>0){if(mode>=4){success=0;constexpr float w[L]={.45f,.35f,.20f};for(int l=0;l<L;l++)success+=w[l]*hit[(h*A+ac)*L+l];}else for(int l=0;l<L;l++)success*=hit[(h*A+ac)*L+l];}Rec r{g,ac,mark,age[h],int(trend[h]),v,int(q[mat].t-q[j].t),success,0};pend.push({mat,seq++,false,r});}
 if((mode==3||mode==6)&&wit[i]>=0&&ok){int best=-1,bestv=std::max(0,v);for(int ac=1;ac<A;ac++){int ix=(h*A+ac)*L;int v2=std::min({val[ix],val[ix+1],val[ix+2]});if(known[ix]&&known[ix+1]&&known[ix+2]&&hit[ix]&&hit[ix+1]&&hit[ix+2]&&v2>bestv){best=ac;bestv=v2;}}if(best>=0){int ix=(h*A+best)*L;int m=std::max({fo[ix],fo[ix+1],fo[ix+2]});Rec r{g,best,mark,age[h],int(trend[h]),bestv,int(q[m].t-q[j].t),true,0};pend.push({wit[i],seq++,true,r});}}
 };
 while(!ev.empty()){
 auto z=ev.top();ev.pop();int i=z.i,h=z.h,j=z.j,g=grp[h],role=g%2;int mark=int(std::lround(x[h*96]*100));int64_t now=q[j].t;bool due=ref[i]>0&&j>=f[i]+ref[i];
 while(!pend.empty()&&pend.top().j<j){auto a=pend.top();pend.pop();a.a.t=q[a.j].t;(a.corr?correct:actual)[a.a.group].push_back(a.a);stats[a.corr?1:0]++;}
 for(auto*book:{&actual[g],&correct[g]})while(!book->empty()&&now-book->front().t>180000)book->pop_front();
 int best=-1;float bestscore=-1e9,bestp=0;float th=gate[role*2],mp=gate[role*2+1];
 if(th<1e5&&(role?mark>=50:mark<=0)&&age[h]<cut-250&&(z.commit<0||role)){
 for(int ac=1;ac<A;ac++){
 int k=(ac-1)/(C*H),c=((ac-1)/H)%C,b=(ac-1)%H,tar=targets[k],dur=std::min(horizons[b],cut-age[h]);
 // Micro forecasts are retained; execution contracts compete at 2,5,10s or remaining life. Recovery capped at 2s.
 if((mode<4&&b<3)||(!role&&(mode<4?b!=3:b>3))||tar<=mark+10||(role?tar<200:tar>100)||dur<250)continue;
 if(z.commit>=0&&tar<=targets[(z.commit-1)/(C*H)])continue;
 if(mode==0&&c)continue; // no-cushion ablation
 const float*a=p+(h*A+ac)*5;const float*im=p+h*A*5;float prob=a[1];if(a[3]<.94f)continue;float gain=a[0]-im[0];if(z.commit<0&&!due)gain=std::min(gain,a[0]-rp[h]);
 // Target attainment must pay for unsuccessful attempts, and shortfall is independently predicted.
 float score=gain-.10f*std::max(0.f,a[4]);
 if(mode>=2&&mode!=4&&score+.35001f>=th){constexpr double weights[4]={.4,.3,.2,.1};double adj=0,bonus=0;for(int w=0;w<4;w++){double sw=0,sy=0,cw=0,cy=0;for(auto it=actual[g].rbegin();it!=actual[g].rend();++it){if(now-it->t>windows[w])break;if(it->action!=ac)continue;double wt=std::exp(-std::abs(it->mark-mark)/100.)*(it->trend==int(trend[h])?1.:.25)*std::exp(-std::abs(it->age-age[h])/5000.);sw+=wt;sy+=wt*it->success;}if(sw){adj+=weights[w]*(sy-prob*sw)/(sw+8);stats[2]++;}if(mode==3||mode==6){for(auto it=correct[g].rbegin();it!=correct[g].rend();++it){if(now-it->t>windows[w])break;if(it->action!=ac)continue;double wt=std::exp(-std::abs(it->mark-mark)/100.)*(it->trend==int(trend[h])?1.:.25)*std::exp(-std::abs(it->age-age[h])/5000.);cw+=wt;cy+=wt*std::min(1.,it->cash/500.);}if(cw){bonus+=weights[w]*.10*cy/(cw+8);stats[3]++;}}}prob=std::clamp(float(prob+adj),0.f,1.f);score+=.25f*float(adj)+float(bonus);}
 if(prob>=mp&&score>=th&&score>bestscore){best=ac;bestscore=score;bestp=prob;}
 }}
 if(best>=0){int r=req[h*A+best];outrow[i]=h;outact[i]=best;outreq[i]=r;outconf[i]=bestp;for(int l=0;l<L;l++){int ix=(h*A+best)*L+l;outfo[i*L+l]=fo[ix];outval[i*L+l]=val[ix];outk[i*L+l]=known[ix];}if(z.commit>=0)prog[i]++;if(role&&r>j&&cross[h*A+best]){int nh=std::lower_bound(ord+off[i],ord+off[i+1],r)-ord;if(nh<off[i+1]&&ord[nh]==r){ev.push({r,i,nh,best});continue;}}final(i,h);continue;}
 if(z.commit>=0){final(i,outrow[i]);continue;}if(due||h+1>=off[i+1]){final(i,off[i]);continue;}ev.push({ord[h+1],i,h+1,-1});
 }
}
