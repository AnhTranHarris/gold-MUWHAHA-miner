// Fast exact path log-partition and gradient for multi-marginal relative-entropy dual.
// No optimizer-specific dependency; scipy L-BFGS consumes this f/g kernel.
#include <algorithm>
#include <cmath>
#include <vector>
extern "C" int dual_fg(int T,int S,const double*start,const double*K,const double*target,const int*active,const double*x,double*value,double*grad,double*out){
 std::vector<double> u(T*S,1.),f(T*S),b(T*S,1.),tmp(S);double zlog=0;int r=0;
 for(int h=0;h<T;++h)if(active[h]){
  double m=0;for(int j=0;j<S-1;++j)m=std::max(m,x[r+j]);
  for(int j=0;j<S-1;++j)u[h*S+j]=std::exp(x[r+j]-m);
  u[h*S+S-1]=std::exp(-m);zlog+=m;r+=S-1;
 }
 for(int h=0;h<T;++h){
  const double*a=h?f.data()+(h-1)*S:start;double sum=0;
  for(int j=0;j<S;++j){double v=0;for(int i=0;i<S;++i)v+=a[i]*K[(h*S+i)*S+j];v*=u[h*S+j];f[h*S+j]=v;sum+=v;}
  if(!(sum>0))return -1;zlog+=std::log(sum);for(int j=0;j<S;++j)f[h*S+j]/=sum;
 }
 for(int h=T-2;h>=0;--h){double sum=0;for(int i=0;i<S;++i){double v=0;for(int j=0;j<S;++j)v+=K[((h+1)*S+i)*S+j]*u[(h+1)*S+j]*b[(h+1)*S+j];b[h*S+i]=v;sum+=v;}if(!(sum>0))return -2;for(int i=0;i<S;++i)b[h*S+i]/=sum;}
 r=0;
 for(int h=0;h<T;++h){double sum=0;for(int j=0;j<S;++j){tmp[j]=f[h*S+j]*b[h*S+j];sum+=tmp[j];}
  if(active[h]){for(int j=0;j<S-1;++j){zlog-=x[r+j]*target[h*S+j];grad[r+j]=tmp[j]/sum-target[h*S+j];}r+=S-1;}
  if(out)for(int i=0;i<S;++i){double den=0;for(int j=0;j<S;++j){double v=K[(h*S+i)*S+j]*u[h*S+j]*b[h*S+j];out[(h*S+i)*S+j]=v;den+=v;}for(int j=0;j<S;++j)out[(h*S+i)*S+j]/=den;}
 }
 *value=zlog;return 0;
}
