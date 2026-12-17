#include <algorithm>
#include <cstdint>
struct Q{int64_t t;int32_t b,a;};
constexpr int T[5]={50,100,200,300,500},LAT[3]={0,250,1000};
int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
extern "C" void teach(const Q*q,const int*f,const int8_t*s,const int*e,int N,int64_t*out){
 for(int i=0;i<N;i++){int a=f[i],end=e[i],cv=cash(q,a,end,s[i]);if(q[end].t-q[a].t>=30000)continue;int first[5]={-1,-1,-1,-1,-1};for(int j=a+1;j<end&&q[j].t-q[a].t<26500;++j){int c=cash(q,a,j,s[i]);for(int k=0;k<5;++k)if(first[k]<0&&c>=T[k])first[k]=j;}
 for(int k=0;k<4;k++){int j=first[k];if(j<0)continue;int sg=s[i]?-1:1;int p=j;while(p>a&&q[p].t>q[j].t-250)--p;int h=j;while(h>a&&q[h].t>q[j].t-1000)--h;int d=sg*(q[j].b+q[j].a-q[p].b-q[p].a),v=sg*(q[j].b+q[j].a-q[h].b-q[h].a);int tr=d>0&&v>0?0:d<0&&v>0?1:d>0&&v<0?2:d<0&&v<0?3:4;int64_t*z=out+((s[i]*4+k)*5+tr)*13;
 z[0]++;z[1]+=cv>=T[k+1];z[2]+=cv;z[3]+=q[end].t-q[j].t;int nx=first[k+1];if(nx>=0){z[4]++;z[5]+=q[nx].t-q[j].t;for(int l=0;l<3;l++){int u=nx+1;while(u<=end&&q[u].t<q[nx].t+LAT[l])++u;if(u<=end){z[6+2*l]++;z[7+2*l]+=cash(q,a,u,s[i])>=T[k+1];}}}z[12]+=cv>=T[k];
 }
 }
}
