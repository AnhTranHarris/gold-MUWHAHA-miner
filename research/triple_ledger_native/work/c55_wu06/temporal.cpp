// Additive temporal teachers and causal quote-regime geometry, no authority.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
struct Q{int64_t t;int32_t b,a;};
constexpr int H=4,L=3,F=72;
constexpr int hs[H]={15000,20000,25000,30000}, lev[L]={150,300,500};
constexpr int span[8]={250,1000,5000,15000,30000,60000,120000,300000};
inline int64_t asof(const Q*q,int64_t end,int64_t t){return std::upper_bound(q,q+end,t,[](int64_t t,const Q&v){return t<v.t;})-q-1;}
inline double mid(Q v){return .5*(double(v.b)+v.a);}
extern "C" int geometry(const Q*q,int64_t n,const int64_t*d,int64_t N,float*out){
 for(int64_t i=0;i<N;++i){auto k=d[i];if(k<0||k>=n)return 1;auto t=q[k].t;float *o=out+i*F;auto p=mid(q[k]);
  for(int h=0;h<8;++h){double lo=p,hi=p,last=p,ret=0,absr=0,sq=0,imb=0,sp=0;int ok=0;
   for(int j=1;j<=8;++j){auto tt=t-int64_t(span[h])*j/8;auto z=asof(q,k+1,tt);
    if(z<0||tt-q[z].t>2000)break;double v=mid(q[z]);double r=last-v;ret+=r;absr+=std::abs(r);sq+=r*r;imb+=(r>0)-(r<0);sp+=q[z].a-q[z].b;lo=std::min(lo,v);hi=std::max(hi,v);last=v;++ok;}
   double scl=std::sqrt(std::max(1.,sq));auto a=o+9*h;
   a[0]=ret/scl;a[1]=std::log1p(scl);a[2]=ret/(1+absr);a[3]=(p-lo)/(1+hi-lo);a[4]=std::log1p(hi-lo);
   a[5]=imb/std::max(1,ok);a[6]=std::log1p(sp/std::max(1,ok));auto z=asof(q,k+1,t-span[h]);a[7]=z>=0?std::log1p(double(k-z)/std::max(.25,span[h]/1000.)):0;a[8]=ok/8.;
  }
 }
 return 0;
}
// 5 states: 0 neither; 1 adverse without zone target; 2 target/no adversity;
// 3 target after adverse; 4 target before adverse and no later recovery.
// Return class, first adverse milliseconds, first recovery ms, accumulated adverse exposure ms,
// and per-horizon cumulative zone peak and terminal executable cash.
extern "C" int temporal(const Q*q,int64_t n,const int64_t*f,int64_t N,int32_t*out,int32_t*cash,uint8_t*valid){
 for(int64_t i=0;i<N;++i){valid[i]=0;auto k=f[i];if(k<0||k+2>=n)continue;auto t=q[k].t;auto e=asof(q,n,t+30000)+1,ready=asof(q,n,t+32000)+1;if(e<=k+2||e>=n||ready>=n)continue;
  bool gap=false;for(auto j=k+1;j<=e;++j)if(q[j].t-q[j-1].t>2000)gap=true;if(gap)continue;
  auto o=out+i*2*L*H*4;auto c=cash+i*2*H*2;bool good=true;
  for(int s=0;s<2;++s){for(int h=0;h<H;++h){
    int hit[L]={},ad[L]={-1,-1,-1},rec[L]={-1,-1,-1},dur[L]={};
    int pk=INT32_MIN,term=INT32_MIN;
    for(auto j=k+2;j<e&&q[j].t-t<=hs[h];++j){
     int a=int(q[j].t-t),b=int(q[j+1].t-t);
     int v=s==0?q[j].b-q[k].a-2:q[k].b-q[j].a-2;
     term=v;int lo=std::max(15000,a),hi=std::min(hs[h],b);
     bool zone=hi>=lo&&!(hi==lo&&a<15000&&b<=15000);
     if(zone)pk=std::max(pk,v);
     for(int l=0;l<L;++l){
      if(v<=-lev[l]){if(ad[l]<0)ad[l]=a;dur[l]+=std::max(0,std::min(hs[h],b)-a);}
      if(zone&&v>=lev[l]){hit[l]=1;if(ad[l]>=0&&rec[l]<0)rec[l]=lo;}
     }
    }
    if(pk==INT32_MIN||term==INT32_MIN){good=false;continue;}
    c[(s*H+h)*2]=pk;c[(s*H+h)*2+1]=term;
    for(int l=0;l<L;++l){auto v=o+((s*L+l)*H+h)*4;v[0]=ad[l]<0?(hit[l]?2:0):!hit[l]?1:rec[l]>=0?3:4;v[1]=ad[l];v[2]=rec[l];v[3]=dur[l];}
   }
  }
  valid[i]=good;
 }
 return 0;
}
