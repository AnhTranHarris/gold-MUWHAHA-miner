#include <algorithm>
#include <cstdint>
#include <array>
struct Q{int64_t t;int32_t b,a;};
constexpr int AG=3,HH=3,LL=2,BAR=3,PR=6,ST=19;
constexpr int ages[AG]={5000,10000,20000},levels[BAR]={50,100,200};
static int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
static int find(const Q*q,int a,int b,int64_t t){return int(std::lower_bound(q+a,q+b,t,[](const Q&x,int64_t y){return x.t<y;})-q);}
extern "C" void atlas(const Q*q,int n,const int*f,const int8_t*s,const int*r,const int8_t*pr,int N,int64_t*out,int64_t*entry){
 for(int i=0;i<N;i++){
  int a=f[i],side=s[i],prov=pr[i];int64_t t0=q[a].t,deadline=t0+30000;int end=a;while(end+1<n&&q[end+1].t<=deadline&&q[end+1].t-q[end].t<=2000)++end;
  int64_t*et=entry+(prov*2+side)*9;et[0]++;
  if(end+1>=n||q[end+1].t<=deadline||q[end+1].t-q[end].t>2000||end<a+2)continue;
  int best=-10000000,opp=best;for(int j=a+2;j<=end;j++){best=std::max(best,cash(q,a,j,side));opp=std::max(opp,cash(q,a,j,1-side));}int rel=(best>opp)-(best<opp)+1;et[1]++;et[2]+=rel==2;et[3]+=rel==0;et[4]+=best;et[5]+=opp;et[6]+=best>0;int ref=a+r[i];if(r[i]>0&&ref<end){et[7]++;et[8]+=cash(q,a,ref+1,side);}
  for(int k=0;k<AG;k++){
   int at=find(q,a+1,end+1,t0+ages[k]);if(at>end||q[at].t>t0+ages[k]+500||(r[i]>0&&at>=ref))continue;
   int mark=cash(q,a,at,side),pos=mark>0;
   for(int l=0;l<LL;l++){
    int delay=l*1000;int nowidx=find(q,at+1,end+1,q[at].t+delay);if(nowidx>end)continue;int now=cash(q,a,nowidx,side);
    for(int h=0;h<HH;h++){
     int64_t lim=h==0?std::min(deadline,q[at].t+2000):h==1?std::min(deadline,q[at].t+5000):deadline;int last=find(q,at,end+1,lim+1)-1;if(last<nowidx)continue;
     std::array<int,BAR> first{},obs{},obsres{},ret{},gain{},loss{},obsfill{};int cursor=nowidx,mx=now,mn=now;
     // Observed triggers include all quote events within horizon, even if no execution can complete by horizon.
     // Retention is measured against current immediately executable exit at the same latency.
     for(int j=at+1;j<=last;j++){
      int md=cash(q,a,j,side)-mark;cursor=std::max(cursor,j+1);while(cursor<=last&&q[cursor].t<q[j].t+delay)++cursor;bool known=cursor<=last;int dv=known?cash(q,a,cursor,side)-now:0;
      if(known){mx=std::max(mx,now+dv);mn=std::min(mn,now+dv);}
      for(int b=0;b<BAR;b++){
       int bar=levels[b];if(known){gain[b]|=dv>=bar;loss[b]|=dv<=-bar;if(!first[b]){if(dv>=bar)first[b]=1;else if(dv<=-bar)first[b]=-1;}}
       if(!obs[b]&&std::abs(md)>=bar){obs[b]=md>0?1:-1;obsres[b]=known;ret[b]=known&&(obs[b]*dv>=bar);obsfill[b]=dv;}
      }
     }
     for(int b=0;b<BAR;b++){
      int64_t*z=out+(((((((k*2+side)*3+rel)*2+pos)*PR+prov)*LL+l)*HH+h)*BAR+b)*ST;
      z[0]++;z[1]+=first[b]==1;z[2]+=first[b]==-1;z[3]+=first[b]==0;z[4]+=obs[b]==1;z[5]+=obs[b]==-1;z[6]+=obs[b]==0;z[7]+=(obs[b]==1&&obsres[b]);z[8]+=(obs[b]==-1&&obsres[b]);z[9]+=(obs[b]==1&&ret[b]);z[10]+=(obs[b]==-1&&ret[b]);z[11]+=gain[b]&&loss[b];z[12]+=mx-now;z[13]+=now-mn;z[14]+=gain[b];z[15]+=loss[b];z[16]+=(b>0&&first[b]==1&&first[b-1]==-1);z[17]+=(b>0&&first[b]==-1&&first[b-1]==1);z[18]+=(obs[b]!=0&&!obsres[b]);
     }
    }
   }
  }
 }
}
