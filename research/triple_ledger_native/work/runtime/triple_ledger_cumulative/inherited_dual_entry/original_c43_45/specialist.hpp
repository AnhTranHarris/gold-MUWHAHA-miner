#pragma once
#include <array>
#include <cmath>
#include <vector>
#include <algorithm>
namespace hg43 {
using namespace std;
constexpr int K=9, G=264;
struct Context{array<float,G> g{};array<float,K> a{};int group=-1,original=-1;bool valid=false;};
// V6 asymmetric reliability and positive-only virtual Brier loss adapted to frozen R99 advisers.
struct Specialist {
 int mode=0;const float* advice=nullptr; const int8_t* original_state=nullptr; const int8_t* group=nullptr;const int8_t* legacy=nullptr;vector<Context> records; vector<double> trace;
 void init(int n,int m,const float*a,const int8_t*st,const int8_t*g,const int8_t*l){mode=m;advice=a;original_state=st;group=g;legacy=l;records.resize(n);trace.assign(12LL*n,0);}
 static double similarity(const Context&a,const Context&b){double d=0;for(int k=0;k<G;++k)d+=abs(a.g[k]-b.g[k]);return exp(-d*4./G);}
 int decide(int k,int st,int chosen,int64_t ordinal,int64_t now,const float*fast,const float*top,const hg41::Ledger&books){
  auto& c=records[k];c.valid=true;c.group=group[k];c.original=chosen;const int experts=(mode>=6)?9:5;for(int i=0;i<180;i++)c.g[i]=tanh(fast[i]);for(int i=0;i<84;i++)c.g[180+i]=tanh(top[i]);st=st<0?6:st;copy(advice+(7LL*k+st)*K,advice+(7LL*k+st+1)*K,c.a.begin());
  double an[2][K]{},aw[2][K]{},au[2][K]{},vn[2][K]{},vl[2][K]{};double nA[2]{},sumA[2]{},nV=0,sumV=0;int ac=0,vc=0;double rescue[2]{},damage[2]{},pn[2]{};double gain[K]{},resc[K]{},dam[K]{},ng[K]{};
  for(size_t i=books.actual.size();i>0;){--i;auto&a=books.actual[i];auto&v=books.perfect[i];if(now-a.ms>120000)break;if(a.fill>=ordinal||a.id<0||size_t(a.id/2)>=records.size())continue;auto&old=records[a.id/2];if(!old.valid)continue;double w=similarity(c,old);bool A=a.settle>=0&&a.settle<ordinal,V=v.mature>=0&&v.mature<ordinal&&v.strict_covered;int s=a.side;if(A){ac++;nA[s]+=w;sumA[s]+=w*tanh(asinh(a.unit_cash/100.));for(int e=0;e<experts;e++)if(isfinite(old.a[e])&&(old.a[e]>0)==bool(s)&&old.a[e]!=0){an[s][e]+=w;aw[s][e]+=w*(a.unit_cash>0);au[s][e]+=w*tanh(asinh(a.unit_cash/100.));}}
   if(V){int best=v.strict_peak[1]>v.strict_peak[0];if(v.strict_peak[best]<=0||v.strict_peak[0]==v.strict_peak[1])continue;vc++;double value=1.+min(2.,max(0.,(v.strict_peak[best]-v.strict_peak[s])/100.));double z=w*value;nV+=z;sumV+=z*(best?1:-1);for(int e=0;e<experts;e++){if(!isfinite(old.a[e]))continue;double support=clamp((1+(best?1:-1)*old.a[e])*.5,0.,1.);vn[best][e]+=z;vl[best][e]+=z*(1-support)*(1-support);}if(A){pn[s]+=w;rescue[s]+=w*(a.unit_cash<=0&&best!=s);damage[s]+=w*(a.unit_cash>0&&best==s);}
    // Source V12 calc: economic gain and rescue versus damage for proposed reversals, on prior matched entries only.
    if(chosen>=0&&old.original==chosen&&old.group==c.group&&c.group>=0){for(int e=0;e<experts;e++){if(!isfinite(old.a[e])||old.a[e]==0||((old.a[e]>0)==bool(chosen)))continue;double a0=v.strict_peak[chosen],b0=v.strict_peak[1-chosen];ng[e]+=w;gain[e]+=w*(b0-a0)/100.;resc[e]+=w*(a0<=0&&b0>0);dam[e]+=w*(a0>0&&b0<=0);}}}
  }
  double pred[2]{};for(int s=0;s<2;s++){double den=0;for(int e=0;e<experts;e++){if(!isfinite(c.a[e]))continue;double reward=(.65*(aw[s][e]-.8*an[s][e])+.35*(au[s][e]-.4*an[s][e]))/(an[s][e]+40.);double loss=(vl[s][e]+10)/(vn[s][e]+40.);double weight=(mode==4||mode==8)?1.:exp(6*reward-8*loss);pred[s]+=weight*clamp((1+(s?1:-1)*c.a[e])*.5,0.,1.);den+=weight;}pred[s]/=den;}
  double A=(sumA[1]/(nA[1]+40.)-sumA[0]/(nA[0]+40.));double V=sumV/(nV+40.);double direct=c.a[4];double auth=pred[1]-pred[0];double d=direct;
  if(mode==1||mode==4||mode==6||mode==8)d=.45*auth+.35*c.a[1]+.20*c.a[2];
  if(mode==2)d=direct+.35*A+.20*V;
  if(mode==3&&chosen>=0)d=direct+(chosen==0?1:-1)*(rescue[chosen]-damage[chosen])/(pn[chosen]+40.);
  int selected=chosen;if(mode&&chosen>=0&&ac>0&&vc>0&&d!=0)selected=d>0;
  if(mode==5&&chosen>=0){selected=legacy[2*k+chosen];d=selected?1:-1;}
  if(mode==7&&chosen>=0){selected=chosen;double best=0.;for(int e=0;e<experts;e++){if(!isfinite(c.a[e])||c.a[e]==0||((c.a[e]>0)==bool(chosen))||ng[e]<=0||gain[e]<=0||resc[e]<dam[e])continue;double v=gain[e]/(ng[e]+40.);if(v>best&&nA[0]>0&&nA[1]>0&&((chosen==0?A:-A)>=0)){best=v;selected=1-chosen;}}d=selected?1:-1;}
  auto*t=trace.data()+12LL*k;t[0]=ordinal;t[1]=chosen;t[2]=selected;t[3]=ac;t[4]=vc;t[5]=auth;t[6]=A;t[7]=V;t[8]=direct;t[9]=d;t[10]=nA[0]+nA[1];t[11]=nV;return selected;
 }
};
}
