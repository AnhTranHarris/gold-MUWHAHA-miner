#include <algorithm>
#include <cmath>
#include <cstdint>
#include <array>
#include <vector>
#include <queue>
struct Q{int64_t t;int32_t b,a;};
constexpr int A=11,L=3,D=96;
constexpr int lat[L]={0,250,1000};
static int cv(const Q*q,int f,int j,int s){return -(s?q[f].b-q[j].a-2:q[j].b-q[f].a-2);}
static int end(const Q*q,int n,int f){int j=f;while(j+1<n&&q[j+1].t-q[j].t<=2000&&q[j+1].t<=q[f].t+30000)++j;return j;}
static int fill(const Q*q,int r,int e,int delay){if(r<0||r>=e)return -1;auto j=std::lower_bound(q+r+1,q+e+1,q[r].t+delay,[](const Q&x,int64_t t){return x.t<t;})-q;return j<=e?int(j):-1;}
// Target requests: absolute break-even / +.5 / +1 / +2 / +3; relative +.5 / +1;
// short recovery, trailing retention; timer. All use only current/past quote marks.
struct Contract{int id,anchor,target,peak;int64_t due;};
static Contract init(const Q*q,int f,int j,int s,int id){int v=cv(q,f,j,s);int target=0;switch(id){case 2:target=0;break;case 3:target=50;break;case 4:target=100;break;case 5:target=200;break;case 6:target=300;break;case 7:target=v+50;break;case 8:target=v+100;break;case 9:target=std::max(0,v+25);break;default:target=0;}return {id,v,target,v,std::min(q[f].t+28000,q[j].t+(id==9?2000:28000))};}
static bool trigger(Contract &c,int v,int64_t t){c.peak=std::max(c.peak,v);if(t>=c.due)return true;if(c.id>=2&&c.id<=9&&v>=c.target)return true;if(c.id==9&&v<=c.anchor-50)return true;if(c.id==10&&c.peak>=std::max(50,c.anchor+25)&&v<=c.peak-30)return true;return false;}
extern "C" void labels(const Q*q,int n,const int*f,const int8_t*s,int N,const int64_t*off,const int*o,int16_t*y,uint8_t*k,int8_t*rel){
 for(int i=0;i<N;i++){int a=f[i],e=end(q,n,a),side=s[i];if(e+1<n&&q[e+1].t>q[a].t+30000&&q[e+1].t-q[e].t<=2000){int b=-10000000,c=b;for(int u=a+2;u<=e;u++){b=std::max(b,cv(q,a,u,0));c=std::max(c,cv(q,a,u,1));}rel[i]=side?((c>b)-(c<b)):((b>c)-(b<c));}
 for(int64_t row=off[i];row<off[i+1];row++){int j=a+o[row],v=cv(q,a,j,side);std::array<Contract,A> cs;std::array<int,A> req;req.fill(-1);req[0]=j;for(int h=1;h<A;h++){cs[h]=init(q,a,j,side,h);if(q[j].t>=cs[h].due||(h>=2&&h<=9&&v>=cs[h].target))req[h]=j;}
 for(int u=j+1;u<=e;u++){int rem=0,w=cv(q,a,u,side);for(int h=1;h<A;h++)if(req[h]<0){if(trigger(cs[h],w,q[u].t))req[h]=u;else rem++;}if(!rem)break;}
 for(int h=0;h<A;h++)for(int l=0;l<L;l++){int z=fill(q,req[h],e,lat[l]);int64_t at=(row*A+h)*L+l;if(z>=0){k[at]=1;y[at]=std::clamp(cv(q,a,z,side),-30000,30000);}}
 }} }
// Every quote is a decision. mode=0 reforecast; mode=1 commit; mode=2 renew at profitable target.
extern "C" void policy(const Q*q,int n,const int*f,const int8_t*s,int N,const int64_t*off,const int*o,const float*X,const float*score,const int8_t*action,const float*th,int mode,int*out){
 for(int i=0;i<N;i++){int a=f[i],side=s[i];out[i]=-1;Contract c{0,0,0,0,0};for(int64_t row=off[i];row<off[i+1];row++){int j=a+o[row],v=cv(q,a,j,side);if(q[j].t>=q[a].t+28000){out[i]=o[row];break;}int group=2*side+(X[row*D]>0);bool allow=score[row]>th[group];int ac=action[row];if(c.id&&mode){bool hit=trigger(c,v,q[j].t);if(!hit)continue;if(mode==1||v<=0||!allow||ac==c.id){out[i]=o[row];break;}c=init(q,a,j,side,ac);if(ac>=2&&ac<=9&&v>=c.target){out[i]=o[row];break;}continue;}if(!allow){out[i]=o[row];break;}if(mode){c=init(q,a,j,side,ac);if(ac>=2&&ac<=9&&v>=c.target){out[i]=o[row];break;}}}}
}
