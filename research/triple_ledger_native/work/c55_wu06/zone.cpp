// Causal first-passage labels and incremental categorical distribution experts.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
constexpr int L=3,H=4,C=25,E=4;
constexpr int lev[L]={150,300,500};
// Passed native temporal teacher arrays: [n,2,4,2] peak/terminal.
// Outputs class [n,3]: 5*parent first-bin + opposite first-bin;
// both-hit winner [n] at 1.50, 0 parent, 1 opposite, 2 tie; -1 otherwise.
extern "C" int labels_zone(const int32_t*cash,const int64_t*side,int n,int32_t*out,int32_t*both){
 for(int i=0;i<n;++i){
  const auto p=cash+i*16; int b=side[i],a=1-b;if(b<0||b>1)return 1;
  for(int l=0;l<L;++l){
   int x=4,y=4;for(int h=0;h<H;++h){
    if(h && (p[b*8+h*2]<p[b*8+(h-1)*2] || p[a*8+h*2]<p[a*8+(h-1)*2]))return 2;
    if(x==4 && p[b*8+h*2]>=lev[l])x=h;
    if(y==4 && p[a*8+h*2]>=lev[l])y=h;
   }out[i*L+l]=5*x+y;
  }
  int v=p[b*8+6],w=p[a*8+6];both[i]=(v>=lev[0]&&w>=lev[0])?(v>w?0:v<w?1:2):-1;
 }
 return 0;
}
// Entropic projection of strictly positive empirical coupling to two
// first-passage marginal distributions. KL projection with positive support.
extern "C" int coupling(const double*prior,const double*ma,const double*mb,double*out){
 for(int l=0;l<L;++l){
  const double *a=ma+5*l,*b=mb+5*l,*r=prior+25*l;double *o=out+25*l;
  for(int i=0;i<C;++i)o[i]=std::max(r[i],1e-12);
  for(int it=0;it<500;++it){
   for(int i=0;i<5;++i){double s=0;for(int j=0;j<5;++j)s+=o[5*i+j];for(int j=0;j<5;++j)o[5*i+j]*=a[i]/s;}
   for(int j=0;j<5;++j){double s=0;for(int i=0;i<5;++i)s+=o[5*i+j];for(int i=0;i<5;++i)o[5*i+j]*=b[j]/s;}
   double err=0;for(int i=0;i<5;++i){double s=0;for(int j=0;j<5;++j)s+=o[5*i+j];err=std::max(err,std::abs(s-a[i]));}
   if(err<1e-9)break;if(it==499)return 1;
  }
 }return 0;
}
extern "C" void soft_predict(const double*x,const double*w,int d,int heads,int c,double*p){
 for(int h=0;h<heads;++h){
  for(int k=0;k<c;++k){const double*wk=w+(h*c+k)*d;double z=0;for(int j=0;j<d;++j)z+=wk[j]*x[j];p[h*c+k]=z;}
  double*pk=p+h*c;double max=*std::max_element(pk,pk+c),sum=0;
  for(int k=0;k<c;++k){pk[k]=std::exp(pk[k]-max);sum+=pk[k];}
  for(int k=0;k<c;++k)pk[k]/=sum;
 }
}
// Updates only on delivered teacher event; AdaGrad with mild regularization
// and non-decaying learning-floor for nonstationarity.
extern "C" void soft_update(const double*x,double*w,double*g,int d,int heads,int c,const int32_t*y,double lr){
 double p[75];soft_predict(x,w,d,heads,c,p);
 for(int h=0;h<heads;++h){if(y[h]<0)continue;for(int k=0;k<c;++k){
  double e=(k==y[h]?1.:0.)-p[h*c+k];int off=(h*c+k)*d;
  for(int j=0;j<d;++j){double v=e*x[j]-.001*w[off+j];g[off+j]=.9995*g[off+j]+v*v;w[off+j]+=lr*v/std::sqrt(g[off+j]+1.);}
 }}
}
