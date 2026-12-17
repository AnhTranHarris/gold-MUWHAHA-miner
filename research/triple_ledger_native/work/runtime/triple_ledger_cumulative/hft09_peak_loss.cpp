#include <algorithm>
#include <cmath>
#include <cstdint>
#include <climits>
struct Q{int64_t t;int32_t b,a;};
constexpr int H=4,A=13,Y=18;constexpr int hz[]={500,2000,5000,10000};constexpr int lat[]={0,250,1000};
int lb(const Q*q,int l,int r,int64_t t){return std::lower_bound(q+l,q+r,t,[](const Q&a,int64_t t){return a.t<t;})-q;}
int cash(const Q*q,int f,int j,int s){return -(s?q[f].b-q[j].a-2:q[j].b-q[f].a-2);}
int endpath(const Q*q,int n,int f){int e=f;while(e+1<n&&q[e+1].t-q[f].t<30000&&q[e+1].t-q[e].t<=2000)++e;return e;}
int fill(const Q*q,int f,int e,int r,int d){int64_t t=r>=0?q[r].t:q[f].t-r-1;int l=r>=0?r+1:lb(q,f+1,e+1,t+1);return lb(q,l,e+1,t+d);}
extern "C" void peak(const Q*q,int n,const int*f,const int8_t*s,const int*j0,const int*stop,int N,float*y,int*req,int*val,uint8_t*k,int*mat,uint8_t*known){
 for(int i=0;i<N;i++){int a=f[i],j=j0[i],e=endpath(q,n,a);if(j<=a||j>e||q[j].t-q[a].t>=26500)continue;int witness=(e+1<n&&q[e+1].t-q[a].t>=30000&&q[e+1].t-q[e].t<=2000)?e+1:-1;if(stop)e=std::min(e,stop[i]);if(j>=e)continue;
 int age=q[j].t-q[a].t,mark=cash(q,a,j,s[i]),best=INT_MIN,bj=j,low=INT_MAX;int peak[4]={INT_MIN,INT_MIN,INT_MIN,INT_MIN};int first5=-1,first7=-1,firstplus=-1,lastplus=-1;
 // Full future labels: robust cash = minimum across three delayed executions at a single observed request.
 for(int u=j;u<=e&&q[u].t-q[a].t<26500;u++){int v=INT_MAX;for(int d:lat){int z=fill(q,a,e,u,d);if(z>e){v=INT_MIN;break;}v=std::min(v,cash(q,a,z,s[i]));}if(v==INT_MIN)continue;int dt=q[u].t-q[j].t;for(int h=0;h<4;h++)if(dt<=hz[h])peak[h]=std::max(peak[h],v);if(v>best){best=v;bj=u;}low=std::min(low,v);if(v>=500&&first5<0)first5=dt;if(v>=700&&first7<0)first7=dt;if(v>=mark+50){if(firstplus<0)firstplus=dt;lastplus=dt;}}
 if(best!=INT_MIN){known[i]=stop?1:(witness>=0);mat[i]=stop?stop[i]:witness;float*p=y+i*Y;p[0]=best/100.;p[1]=(q[bj].t-q[j].t)/1000.;p[2]=low/100.;for(int h=0;h<4;h++)p[3+h]=peak[h]==INT_MIN?0:peak[h]/100.;for(int h=0;h<5;h++)p[7+h]=best>=(int[]){200,300,500,700,1000}[h];p[12]=first5>=0&&first5<=2000;p[13]=first5>=0&&first5<=5000;p[14]=first5>=0&&first5<=10000;p[15]=firstplus>=0;p[16]=lastplus<0?0:lastplus/1000.;p[17]=first7>=0;}
 // 0 immediate; 1..4 fixed continuation timers; 5..12 target $3/5/7/10 with protection or no floor, 26.5s timer.
 for(int ac=0;ac<A;ac++){int r=j;if(ac>=1&&ac<=4)r=-std::min(26500,age+hz[ac-1])-1;else if(ac>=5){int target=(int[]){300,500,700,1000}[(ac-5)/2];int cushion=std::clamp((q[j].a-q[j].b)/2,5,30);int floor=mark-std::max(45,mark/4);r=-26501;for(int u=j+1;u<=e&&q[u].t-q[a].t<26500;u++){int v=cash(q,a,u,s[i]);if(v>=target+cushion||((ac-5)%2&&v<=floor)){r=u;break;}}}req[i*A+ac]=r;for(int l=0;l<3;l++){int z=fill(q,a,e,r,lat[l]);int o=(i*A+ac)*3+l;if(z<=e){k[o]=1;val[o]=cash(q,a,z,s[i]);}}}
 }
}
