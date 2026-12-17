#pragma once
#include <array>
#include <cmath>
#include <vector>
#include <algorithm>
namespace hg43 {
using namespace std;
constexpr int K=9, G=264;
struct Context{array<float,G> g{};array<float,K> a{};int group=-1,original=-1;bool valid=false; double recent_cash=0.;};
// V6 asymmetric reliability and positive-only virtual Brier loss adapted to frozen R99 advisers.
struct Specialist {
 int mode=0;const float* advice=nullptr; const int8_t* original_state=nullptr; const int8_t* group=nullptr;const int8_t* legacy=nullptr;vector<Context> records; vector<double> trace;
 void init(int n,int m,const float*a,const int8_t*st,const int8_t*g,const int8_t*l){mode=m;advice=a;original_state=st;group=g;legacy=l;records.resize(n);trace.assign(12LL*n,0);}
 static double similarity(const Context&a,const Context&b){double d=0;for(int k=0;k<G;++k)d+=abs(a.g[k]-b.g[k]);return exp(-d*4./G);}
 int decide(int k,int st,int chosen,int64_t ordinal,int64_t now,const float*fast,const float*top,const hg41::Ledger&books){
  auto& c=records[k];c.valid=true;c.group=group[k];c.original=chosen;const int experts=(mode>=6)?9:5;for(int i=0;i<180;i++)c.g[i]=tanh(fast[i]);for(int i=0;i<84;i++)c.g[180+i]=tanh(top[i]);st=st<0?6:st;copy(advice+(7LL*k+st)*K,advice+(7LL*k+st+1)*K,c.a.begin());
  double an[2][K]{},aw[2][K]{},au[2][K]{},vn[2][K]{},vl[2][K]{};double nA[2]{},sumA[2]{},nV=0,sumV=0;int ac=0,vc=0;double rescue[2]{},damage[2]{},pn[2]{};double gain[K]{},resc[K]{},dam[K]{},ng[K]{}; double exN[K]{},ex15[K]{},ex30[K]{},exActual[K]{},exRescue[K]{},exDamage[K]{},exWorst[K]{}; double robustN[K]{},robustGain[K][3]{},robustLateN[K]{},robustLateGain[K][3]{},robustFirst[K][3]{},robustRescue[K]{},robustDamage[K]{},actualSideN[K][2]{},actualSideGain[K][2]{}; double earlyGain[K]{},earlyResc[K]{},earlyDam[K]{},earlyN[K]{},lateGain[K]{},lateN[K]{},firstGain[K]{},actualN[K]{},lossGain[K]{};
  // Causal 120s signed actual evidence: evaluate context independently of virtual maturity.
  for(size_t i=books.actual.size();i>0;){--i;const auto &a=books.actual[i];if(now-a.ms>120000)break;if(a.settle>=0&&a.settle<ordinal)c.recent_cash+=a.unit_cash/100.;}
  for(size_t i=books.actual.size();i>0;){--i;auto&a=books.actual[i];auto&v=books.perfect[i];if(now-a.ms>120000)break;if(a.fill>=ordinal||a.id<0||size_t(a.id/2)>=records.size())continue;auto&old=records[a.id/2];if(!old.valid)continue;double w=similarity(c,old);bool A=a.settle>=0&&a.settle<ordinal,V=v.mature>=0&&v.mature<ordinal&&v.strict_covered;int s=a.side;if(A){ac++;nA[s]+=w;sumA[s]+=w*tanh(asinh(a.unit_cash/100.));for(int e=0;e<experts;e++)if(isfinite(old.a[e])&&(old.a[e]>0)==bool(s)&&old.a[e]!=0){an[s][e]+=w;aw[s][e]+=w*(a.unit_cash>0);au[s][e]+=w*tanh(asinh(a.unit_cash/100.));}}
   if(mode>=15&&chosen>=0&&old.original==chosen&&A&&s==chosen&&V&&v.early_mature>=0&&v.early_mature<ordinal&&v.early_covered){
    const int other=1-chosen;
    const auto&b=v.executable[0][chosen];const auto&o=v.executable[0][other];const auto&b30=v.executable[1][chosen];const auto&o30=v.executable[1][other];
    // No-trigger is zero for this fixed hypothetical exit policy; triggered but unsettled is unknown and excluded.
    if(b.known()&&o.known()&&b30.known()&&o30.known()){
     for(int e=0;e<experts;e++){
      if(!isfinite(old.a[e])||old.a[e]==0||((old.a[e]>0)==bool(chosen)))continue;
      exN[e]+=w;ex15[e]+=w*(o.mean()-b.mean())/100.;ex30[e]+=w*(o30.mean()-b30.mean())/100.;
      exRescue[e]+=w*(a.unit_cash<0&&o.mean()>0);exDamage[e]+=w*(a.unit_cash>0&&o.mean()<=0);
      exActual[e]+=w*(o.mean()-a.unit_cash)/100.;
      double minadv=1e30;for(int h=0;h<4;h++)minadv=std::min(minadv,double(o.cash[h]-b.cash[h]));exWorst[e]+=w*minadv/100.;
     }
    }
   }
   if(mode>=12&&mode<=14&&chosen>=0&&old.original==chosen){
     for(int e=0;e<experts;e++){
       if(!isfinite(old.a[e])||old.a[e]==0||((old.a[e]>0)==bool(chosen)))continue;
       const int other=1-chosen;
       // Positive run floor and first confirmation, side-specific, based only on strictly matured evidence.
       if(v.early_mature>=0&&v.early_mature<ordinal&&v.early_covered){
         const auto&pp=v.persistence[0][chosen];const auto&qq=v.persistence[0][other];
         robustN[e]+=w;
         for(int h=0;h<3;h++){robustGain[e][h]+=w*(qq.best[h]-pp.best[h])/100.;robustFirst[e][h]+=w*((qq.first[h]>=0&&(pp.first[h]<0||qq.first[h]<pp.first[h]))-(pp.first[h]>=0&&(qq.first[h]<0||pp.first[h]<qq.first[h])));}
         robustRescue[e]+=w*(pp.best[1]==0&&qq.best[1]>0);robustDamage[e]+=w*(pp.best[1]>0&&qq.best[1]==0);
       }
       if(V){const auto&pp=v.persistence[1][chosen];const auto&qq=v.persistence[1][other];robustLateN[e]+=w;for(int h=0;h<3;h++)robustLateGain[e][h]+=w*(qq.best[h]-pp.best[h])/100.;}
       // Actual book is separate and only signed matured settlements are eligible; observational contrast.
       if(A){int k=(s==other);actualSideN[e][k]+=w;actualSideGain[e][k]+=w*tanh(asinh(a.unit_cash/100.));}
     }
   }
   if(mode>=9&&mode<=11&&chosen>=0&&old.original==chosen){
     // Compare a specialist's historical proposed reversal to the inherited direction; preserve independent actual and virtual evidence.
     // Match loss-regime only in mode 11; do not allow a loss label to masquerade as a bad direction.
     const double cw=w*((mode!=11||(c.recent_cash<0)==(old.recent_cash<0))?1.:0.);
     for(int e=0;e<experts;e++){if(!isfinite(old.a[e])||old.a[e]==0||((old.a[e]>0)==bool(chosen)))continue;const int other=1-chosen;
       if(v.early_mature>=0&&v.early_mature<ordinal&&v.early_covered){const double p=v.early_peak[chosen],q=v.early_peak[other];earlyN[e]+=cw;earlyGain[e]+=cw*(q-p)/100.;earlyResc[e]+=cw*(p<=0&&q>0);earlyDam[e]+=cw*(p>0&&q<=0);}
       if(V){const double p=v.strict_peak[chosen],q=v.strict_peak[other];lateN[e]+=cw;lateGain[e]+=cw*(q-p)/100.;const int64_t p0=v.first_positive[chosen],q0=v.first_positive[other];firstGain[e]+=cw*((q0>=0&&(p0<0||q0<p0))-(p0>=0&&(q0<0||p0<q0)));if(A&&s==chosen){actualN[e]+=cw;lossGain[e]+=cw*((a.unit_cash<=0&&p<=0&&q>0)-(a.unit_cash>0&&q<=0));}}
     }
   }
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
  if(mode>=9&&mode<=11&&chosen>=0){selected=chosen;double best=0.;for(int e=0;e<experts;e++){
    if(!isfinite(c.a[e])||c.a[e]==0||((c.a[e]>0)==bool(chosen))||earlyN[e]<=0||earlyGain[e]<=0||earlyResc[e]<=earlyDam[e]||actualN[e]<=0||lossGain[e]<0)continue;
    // A: 15s exclusive rescue/damage. B: additionally require positive 30s economic and first-passage evidence. C: B with loss-regime-specific history.
    if(mode>=10&&(lateN[e]<=0||lateGain[e]<=0||firstGain[e]<=0))continue;
    double g=earlyGain[e]/(earlyN[e]+40.);if(mode>=10)g=std::min(g,lateGain[e]/(lateN[e]+40.));if(g>best){best=g;selected=1-chosen;}}
   d=selected?1:-1;}
  if(mode>=12&&mode<=14&&chosen>=0){selected=chosen;double best=0.;
    for(int e=0;e<experts;e++){
      if(!isfinite(c.a[e])||c.a[e]==0||((c.a[e]>0)==bool(chosen))||robustN[e]<=0||robustGain[e][1]<=0||robustRescue[e]<robustDamage[e])continue;
      // 12: fixed 500ms persistence objective. 13: robust across inherited physical clocks and mature 30s. 14: also require observed signed actual contrast.
      double g=robustGain[e][1]/(robustN[e]+40.);
      if(mode>=13){if(robustLateN[e]<=0||robustFirst[e][1]<=0)continue;for(int h=0;h<3;h++)g=std::min(g,std::min(robustGain[e][h]/(robustN[e]+40.),robustLateGain[e][h]/(robustLateN[e]+40.)));}
      if(mode==14){if(actualSideN[e][0]<=0||actualSideN[e][1]<=0)continue;double a=actualSideGain[e][1]/(actualSideN[e][1]+40.)-actualSideGain[e][0]/(actualSideN[e][0]+40.);if(a<=0)continue;}
      if(g>best&&ac>0&&vc>0){best=g;selected=1-chosen;}
    }d=selected?1:-1;
  }
  if(mode>=15&&chosen>=0){selected=chosen;double best=0.;
    for(int e=0;e<experts;e++){
      if(!isfinite(c.a[e])||c.a[e]==0||((c.a[e]>0)==bool(chosen))||exN[e]<=0||ex15[e]<=0||ex30[e]<=0||exRescue[e]<=exDamage[e])continue;
      double g=std::min(ex15[e],ex30[e])/(exN[e]+40.);
      // More conservative variant requires paired actual economic gain and robust latency dominance.
      if(mode==16){g=std::min(g,std::min(exActual[e],exWorst[e])/(exN[e]+40.));}
      if(g>best&&ac>0&&vc>0){best=g;selected=1-chosen;}
    }d=selected?1:-1;
  }
  auto*t=trace.data()+12LL*k;t[0]=ordinal;t[1]=chosen;t[2]=selected;t[3]=ac;t[4]=vc;t[5]=auth;t[6]=A;t[7]=V;t[8]=direct;t[9]=d;t[10]=nA[0]+nA[1];t[11]=nV;return selected;
 }
};
}
