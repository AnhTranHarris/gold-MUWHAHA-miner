#include <algorithm>
#include <cstdint>
#include <cmath>
struct Q {int64_t t; int32_t b,a;};
// Two-sided, pre-decision shadow cohorts. Both hypothetical directions at each past fill.
// No future labels, no fills at or beyond the current decision, no discontinuous quote paths.
extern "C" void bilateral(const Q*q,const int32_t*gap,const int32_t*f,int n,const int32_t*d,int N,float*out){
 constexpr int W[]={250,1000,3000,7000,14000,26500};int left=0,right=0;
 for(int i=0;i<N;i++){int j=d[i];while(right<n&&f[right]<=j)right++;while(left<right&&q[j].t-q[f[left]].t>W[5])left++;
 double sum[6][2]{},p[6][2]{},l[6][2]{},mx[6][2]{},mom[6][2]{};int ct[6]{};
 for(int k=left;k<right;k++){int u=f[k];if(gap[u]!=gap[j])continue;int age=q[j].t-q[u].t; if(age<0)continue;
  double v[2]={double(q[j].b-q[u].a-2)/100.,double(q[u].b-q[j].a-2)/100.};
  for(int w=0;w<6;w++)if(age<=W[w]){ct[w]++;for(int s=0;s<2;s++){sum[w][s]+=v[s];p[w][s]+=v[s]>0;l[w][s]+=v[s]<=-.5;mx[w][s]=std::max(mx[w][s],v[s]);mom[w][s]+=v[s]*age/W[w];}}
 }
 for(int w=0;w<6;w++)for(int s=0;s<2;s++){float*z=out+(i*12+w*2+s)*6;double den=std::max(1,ct[w]);z[0]=log1p(ct[w]);z[1]=sum[w][s]/den;z[2]=p[w][s]/den;z[3]=l[w][s]/den;z[4]=mx[w][s];z[5]=mom[w][s]/den;}
 }
}
// Direct pre-entry path morphology: exact quote travel, price location and renewal across nested time windows.
extern "C" void path(const Q*q,const int32_t*gap,const int32_t*d,int N,float*out){
 constexpr int W[]={100,250,500,1000,3000,7000,14000};
 for(int i=0;i<N;i++){int j=d[i];double m=.5*(q[j].a+q[j].b);for(int w=0;w<7;w++){int k=j;double lo=m,hi=m,tv=0,rv=0,pos=0,neg=0,sp=0;while(k>0&&gap[k-1]==gap[j]&&q[j].t-q[k-1].t<=W[w]){double p=.5*(q[k-1].a+q[k-1].b),v=.5*(q[k].a+q[k].b)-p;lo=std::min(lo,p);hi=std::max(hi,p);tv+=abs(v);rv+=v*v;pos+=v>0;neg+=v<0;sp+=q[k].a-q[k].b;k--;}
 double disp=m-.5*(q[k].a+q[k].b);float*z=out+(i*7+w)*10;z[0]=disp/100.;z[1]=disp/(1+tv);z[2]=tv/100.;z[3]=sqrt(rv)/100.;z[4]=(m-lo)/100.;z[5]=(hi-m)/100.;z[6]=(pos-neg)/std::max(1,j-k);z[7]=(q[j].t-q[k].t)/double(W[w]);z[8]=log1p(j-k);z[9]=(q[j].a-q[j].b-sp/std::max(1,j-k))/100.;}
 }
}
// Matured shadow books: actual fixed-timer outcomes (including failures) and independent positive best-contract alternatives.
// Known both sides required for each book; time is record maturity, never fill time. Same formation, original side.
extern "C" void books(const int64_t*t,const int64_t*mat,const int32_t*group,const uint8_t*known,const int32_t*y,const int32_t*best,int n,float*out){
 constexpr int W[]={7000,14000,45000,180000};int left=0,right=0;
 for(int i=0;i<n;i++){while(right<i&&mat[right]<t[i])right++;while(left<right&&mat[left]<t[i]-W[3])left++;
 double cash[4][2]{},win[4][2]{},pc[4][2]{},pm[4][2]{};int cnt[4]{};
 for(int j=left;j<right;j++){if(!known[j]||group[j]!=group[i])continue;int age=t[i]-mat[j];for(int w=0;w<4;w++)if(age<=W[w]){cnt[w]++;for(int s=0;s<2;s++){double v=y[j*2+s]/100.,b=best[j*2+s]/100.;cash[w][s]+=v;win[w][s]+=v>0;if(b>0){pc[w][s]++;pm[w][s]+=b;}}}}
 for(int w=0;w<4;w++)for(int s=0;s<2;s++){float*z=out+(i*8+w*2+s)*5;double den=std::max(1,cnt[w]);z[0]=log1p(cnt[w]);z[1]=cash[w][s]/den;z[2]=win[w][s]/den;z[3]=pc[w][s]/den;z[4]=pm[w][s]/std::max(1.,pc[w][s]);}
 }
}
