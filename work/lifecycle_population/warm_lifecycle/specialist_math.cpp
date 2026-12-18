// Frozen local economic cluster geometry; exact winning label is certified
// only when a conservative margin excludes floating-point reordering ties.
#include <cstdint>
#include <cmath>
#include <limits>
extern "C" int tl_local_cluster(const double*x,const double*centers,const double*norm,
 int nf,int nc,double bound,double*margin){
 if(!x||!centers||!norm||!margin||nf<1||nc<2||!std::isfinite(bound)||bound<0)return -1;
 for(int k=0;k<nf;++k)if(!std::isfinite(x[k])||std::abs(x[k])>5.)return -1;
 double best=std::numeric_limits<double>::infinity(),next=best;int winner=-1;
 for(int j=0;j<nc;++j){
   const double*c=centers+int64_t(j)*nf;double dot=0.;
   for(int k=0;k<nf;++k)dot+=x[k]*c[k];
   double v=norm[j]-2.*dot;
   if(!std::isfinite(v))return -1;
   if(v<best){next=best;best=v;winner=j;}else if(v<next)next=v;
 }
 *margin=next-best;
 // Both candidate and original may differ by at most the supplied bound;
 // ambiguous/tie cases go to the original Cython KMeans predictor.
 return *margin>2.*bound?winner:-1;
}
