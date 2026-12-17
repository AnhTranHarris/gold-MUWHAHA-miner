// Numerically equivalent C++ coordinate IPFP for relaxed marginal path KL.
#include <algorithm>
#include <cmath>
#include <vector>
#include <cstring>
extern "C" int soft_bridge(int N,int S,const double* start,const double*K,const double*target,const int*act,double strength,double tol,int maxit,double*out,double*stats){
 std::vector<double> U(N*S,1.),B(N*S,1.),a(S),p(S),m(S),v(S);
 const double power=strength/(1+strength);
 auto normalize=[S](double*x){double sum=0;for(int j=0;j<S;++j)sum+=x[j];if(!(sum>0&&std::isfinite(sum)))return false;for(int j=0;j<S;++j)x[j]/=sum;return true;};
 auto backward=[&](){std::fill(B.begin(),B.end(),1.);for(int h=N-2;h>=0;--h){for(int j=0;j<S;++j){double s=0;for(int k=0;k<S;++k)s+=K[((h+1)*S+j)*S+k]*U[(h+1)*S+k]*B[(h+1)*S+k];B[h*S+j]=s;}if(!normalize(&B[h*S]))return false;}return true;};
 for(int it=1;it<=maxit;++it){
  if(!backward())return 1;
  std::copy(start,start+S,a.begin());
  for(int h=0;h<N;++h){for(int j=0;j<S;++j){double z=0;for(int i=0;i<S;++i)z+=a[i]*K[(h*S+i)*S+j];p[j]=z;}
   if(act[h]){double mx=-INFINITY;for(int j=0;j<S;++j){v[j]=power*(std::log(target[h*S+j])-std::log(std::max(p[j]*B[h*S+j],1e-280)));mx=std::max(mx,v[j]);}
    for(int j=0;j<S;++j)U[h*S+j]=std::exp(v[j]-mx);}
   for(int j=0;j<S;++j)a[j]=p[j]*U[h*S+j];
   if(!normalize(a.data()))return 2;
  }
  if(it%4==0||it==maxit){if(!backward())return 3;std::copy(start,start+S,a.begin());double err=0,res=0;
   for(int h=0;h<N;++h){for(int i=0;i<S;++i){double*row=out+(h*S+i)*S;for(int j=0;j<S;++j)row[j]=K[(h*S+i)*S+j]*U[h*S+j]*B[h*S+j];if(!normalize(row))return 4;}
    for(int j=0;j<S;++j){double z=0;for(int i=0;i<S;++i)z+=a[i]*out[(h*S+i)*S+j];m[j]=z;}a=m;
    if(act[h]){double mx=-INFINITY;for(int j=0;j<S;++j){v[j]=std::log(target[h*S+j])-std::log(U[h*S+j])/strength;mx=std::max(mx,v[j]);}
     for(int j=0;j<S;++j)v[j]=std::exp(v[j]-mx);if(!normalize(v.data()))return 5;
     for(int j=0;j<S;++j){err=std::max(err,std::abs(a[j]-v[j]));res=std::max(res,std::abs(a[j]-target[h*S+j]));}}
   }
   stats[0]=err;stats[1]=it;stats[2]=res;if(err<tol)return 0;
  }
 }
 return 0;
}
