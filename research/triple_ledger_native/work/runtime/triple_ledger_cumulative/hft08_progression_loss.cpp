#include <algorithm>
#include <cmath>
#include <cstdint>
#include <array>
struct Q{int64_t t;int32_t b,a;};
constexpr int F=90,A=81,cut=26500;
constexpr int tiers[]={100,200,300,500,700,1000,1500};
constexpr int windows[]={50,100,250,500,750,1000,2000,3000,7000,14000,45000,180000};
constexpr int ticks[]={2,5,13,32};
constexpr int lat[]={0,250,1000},hz[]={500,2000,5000,30000};
int cash(const Q*q,int f,int j,int s){return -(s?q[f].b-q[j].a-2:q[j].b-q[f].a-2);}
int lb(const Q*q,int a,int e,int64_t t){return std::lower_bound(q+a,q+e,t,[](const Q&x,int64_t t){return x.t<t;})-q;}
int fill(const Q*q,int f,int e,int req,int delay){int64_t t=req>=0?q[req].t:q[f].t-req-1;int st=req>=0?req+1:lb(q,f+1,e+1,t+1);return lb(q,st,e+1,t+delay);}
int endpath(const Q*q,int n,int f){int e=f;while(e+1<n&&q[e+1].t-q[f].t<30000&&q[e+1].t-q[e].t<=2000)++e;return e;}
// Return first observed threshold crossing. Only used to schedule observable decision events.
extern "C" void anchors(const Q*q,int n,const int*f,const int8_t*s,int N,const int*stop,int*out){for(int i=0;i<N;i++){int a=f[i],e=endpath(q,n,a);if(stop) e=std::min(e,stop[i]);for(int j=a+1;j<=e&&q[j].t-q[a].t<cut;j++){int v=cash(q,a,j,s[i]);for(int k=0;k<4;k++)if(out[i*4+k]<0&&v>=tiers[k])out[i*4+k]=j;}}}
extern "C" void scan(const Q*q,int n,const int*f,const int8_t*s,const int*j0,const int*stop,int N,const double*travel,const double*sq,const int*start,float*x,int*target,int*req,int*fo,int*val,uint8_t*k,uint8_t*cross,int*arr,int*wit,int*stage){
 for(int i=0;i<N;i++){int a=f[i],j=j0[i];if(j<=a||j>=n||start[j]>a||q[j].t-q[a].t>=cut)continue;int e=endpath(q,n,a);if(stop)e=std::min(e,stop[i]);if(j>e)continue;int mark=cash(q,a,j,s[i]),age=q[j].t-q[a].t,sign=s[i]?-1:1;int next=0;while(next<6&&tiers[next]<std::max(200,mark+15))next++;stage[i]=std::min(4,std::max(0,int(std::upper_bound(tiers,tiers+7,mark)-tiers)-1));
 float*b=x+i*F;int peak=mark,low=mark,pk=j;int first[4]={-1,-1,-1,-1};for(int u=a;u<=j;u++){int v=cash(q,a,u,s[i]);if(v>peak){peak=v;pk=u;}low=std::min(low,v);for(int z=0;z<4;z++)if(first[z]<0&&v>=tiers[z])first[z]=u;}
 b[0]=mark/100.;b[1]=age/1000.;b[2]=peak/100.;b[3]=low/100.;b[4]=(peak-mark)/100.;b[5]=(q[j].t-q[pk].t)/1000.;b[6]=(q[j].a-q[j].b)/100.;b[7]=(q[j].t-q[j-1].t)/1000.;b[8]=(j-a)/(1.+age/1000.);b[9]=double(q[j].t%86400000)/86400000.;b[10]=s[i];b[11]=next;for(int z=0;z<4;z++)b[12+z]=first[z]<0?-1:(q[j].t-q[first[z]].t)/1000.;
 for(int z=0;z<12;z++){int l=std::max(start[j],lb(q,0,j+1,q[j].t-windows[z]));double d=sign*.005*(double(q[j].b)+q[j].a-q[l].b-q[l].a),p=travel[j]-travel[l],v=sq[j]-sq[l];float*g=b+16+5*z;g[0]=d;g[1]=d/std::max(.01,p);g[2]=p;g[3]=std::sqrt(std::max(0.,v));g[4]=double(q[j].t-q[l].t)/windows[z];}
 for(int z=0;z<4;z++){int l=std::max(start[j],j-ticks[z]+1);double d=sign*.005*(double(q[j].b)+q[j].a-q[l].b-q[l].a);b[76+2*z]=d;b[77+2*z]=d/std::max(.01,travel[j]-travel[l]);}
 int spread=q[j].a-q[j].b;int adaptive=std::clamp(int(std::lround(8+0.3*spread+60*b[16+5*3+3]+8*b[7])),5,60);int retreat=std::clamp(int(std::lround(25+100*b[16+5*5+3])),30,120);b[84]=adaptive/100.;b[85]=retreat/100.;b[86]=b[16+5*2]-b[16+5*5];b[87]=b[16+5*8+1]-b[16+5*9+1];
 // Historical adverse liquidation-price change over 250ms and 1s; all endpoints <= current quote.
 int losses[128],nl=0;for(int w=0;w<4;w++){int l=std::max(start[j],lb(q,0,j+1,q[j].t-windows[8+w]));for(int n=0;n<16;n++){int u=l+(j-l)*n/16;for(int dur:{250,1000}){int v=lb(q,u,j+1,q[u].t+dur);if(v<=j&&q[v].t-q[u].t<=dur+1000){int dv=s[i]?q[v].a-q[u].a:q[u].b-q[v].b;losses[nl++]=std::max(0,dv);}}}}int qt=15;if(nl){int k=(nl-1)*4/5;std::nth_element(losses,losses+k,losses+nl);qt=std::clamp(losses[k],5,80);}b[88]=qt/100.;b[89]=nl/128.;int c[5]={0,15,30,adaptive,qt};int t0[2]={tiers[next],tiers[std::min(next+1,6)]};int firsthit[2][5],floor[2]={-1,-1};for(auto&row:firsthit)for(int&v:row)v=-1;
 for(int u=j+1;u<=e&&q[u].t-q[a].t<cut;u++){int v=cash(q,a,u,s[i]);if(floor[0]<0&&v<=mark-30)floor[0]=u;if(floor[1]<0&&v<=mark-retreat)floor[1]=u;for(int z=0;z<2;z++)for(int cc=0;cc<5;cc++)if(firsthit[z][cc]<0&&v>=t0[z]+c[cc])firsthit[z][cc]=u;}
 if(!stop&&e+1<n&&q[e+1].t-q[a].t>=30000&&q[e+1].t-q[e].t<=2000)wit[i]=e+1;
 for(int ac=0;ac<A;ac++){int ix=i*A+ac,r=j,tar=0;bool cr=false;if(ac){int z=(ac-1)/40,cc=((ac-1)/8)%5,h=((ac-1)/2)%4,fl=(ac-1)%2;tar=t0[z];int due=std::min(cut,age+hz[h]);r=-due-1;int u=firsthit[z][cc],v=floor[fl];if(u>=0&&(v<0||u<v)&&q[u].t-q[a].t<due){r=u;cr=true;}else if(v>=0&&q[v].t-q[a].t<due)r=v;}
 target[ix]=tar;req[ix]=r;cross[ix]=cr;arr[ix]=cr?q[r].t-q[j].t:-1;for(int l=0;l<3;l++){int u=fill(q,a,e,r,lat[l]);int o=ix*3+l;if(u<=e){fo[o]=u;val[o]=cash(q,a,u,s[i]);k[o]=1;}}}
 }
}
