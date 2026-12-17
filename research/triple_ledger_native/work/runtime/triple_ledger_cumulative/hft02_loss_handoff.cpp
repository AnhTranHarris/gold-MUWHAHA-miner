#include "hft02_loss_target.cpp"
constexpr int HN=4;constexpr int MS[HN]={100,250,500,1000};
extern "C" void micro_labels(const Q*q,int n,const int*f,const int8_t*s,int N,const int64_t*off,const int*o,int16_t*y,uint8_t*k,int8_t*rel){
 for(int i=0;i<N;i++){int a=f[i],e=end(q,n,a),side=s[i];if(e+1<n&&q[e+1].t>q[a].t+30000&&q[e+1].t-q[e].t<=2000){int b=-10000000,c=b;for(int u=a+2;u<=e;u++){b=std::max(b,cv(q,a,u,0));c=std::max(c,cv(q,a,u,1));}rel[i]=side?((c>b)-(c<b)):((b>c)-(b<c));}
 for(int64_t row=off[i];row<off[i+1];row++){int j=a+o[row];int rr[HN];for(int h=0;h<HN;h++){auto due=std::min(q[a].t+28000,q[j].t+MS[h]);rr[h]=std::lower_bound(q+j+1,q+e+1,due,[](const Q&x,int64_t t){return x.t<t;})-q;}
 for(int l=0;l<L;l++){int b=fill(q,j,e,lat[l]);for(int h=0;h<HN;h++){int z=fill(q,rr[h],e,lat[l]);int64_t at=(row*HN+h)*L+l;if(b>=0&&z>=0){y[at]=std::clamp(cv(q,a,z,side)-cv(q,a,b,side),-30000,30000);k[at]=1;}}}
 }} }
// A long-horizon contract is an opportunity forecast, not an unconditional authority to defer capture.
// Once a selected absolute/relative economic target is reached, short-horizon capture becomes authoritative.
extern "C" void handoff(const Q*q,int n,const int*f,const int8_t*s,int N,const int64_t*off,const int*o,const float*X,const float*longv,const int8_t*action,const float*shortv,const float*th,int mode,float mt,int*out,int64_t*stats){
 std::fill(stats,stats+4,0);for(int i=0;i<N;i++){int a=f[i],side=s[i],target=10000000;bool armed=false;out[i]=-1;for(int64_t row=off[i];row<off[i+1];row++){int j=a+o[row],v=cv(q,a,j,side),group=2*side+(v>0);bool keep=longv[row]>th[group];if(q[j].t>=q[a].t+28000){out[i]=o[row];break;}
 // Target must have been established from an earlier quote; no retrospective choice.
 if(v>=target&&v>0){armed=true;stats[0]++;target=10000000;}
 if((mode&1)&&armed&&v>0){keep=shortv[row]>mt;stats[1]++;}
 if((mode&2)&&v<=0&&!keep&&shortv[row]>mt){keep=true;stats[2]++;}
 if(!keep){out[i]=o[row];if(armed&&v>0)stats[3]++;break;}
 if(!armed&&target==10000000){int ac=action[row];auto c=init(q,a,j,side,ac);if(ac>=3&&ac<=8&&c.target>v)target=c.target;}
 if(v<=0)armed=false;
 }} }
