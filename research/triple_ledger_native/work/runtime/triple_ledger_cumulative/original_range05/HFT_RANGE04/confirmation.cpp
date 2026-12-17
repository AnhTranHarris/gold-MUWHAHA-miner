#include <algorithm>
#include <cstdint>
#include <cmath>
struct Q{int64_t t;int32_t b,a;};
static double mid(const Q*q,int i){return .5*(double(q[i].a)+q[i].b);}
extern "C" void observe(const Q*q,int n,const int*f,int N,int delay,int*dec,int*fill,float*out){
 for(int i=0;i<N;i++){int p=f[i]-1;dec[i]=fill[i]=-1;float*x=out+24*i;std::fill(x,x+24,0);if(p<0||p+1>=n)continue;int j=p;while(j+1<n&&q[j].t<q[p].t+delay){j++;if(q[j].t-q[j-1].t>2000)break;}
 if(j+1>=n||q[j].t<q[p].t+delay||q[j].t-q[p].t>delay+1500||q[j+1].t-q[j].t>2000)continue;bool ok=true;for(int k=p+1;k<=j;k++)if(q[k].t-q[k-1].t>2000)ok=false;if(!ok)continue;dec[i]=j;fill[i]=j+1;double up=0,down=0,var=0;for(int k=p+1;k<=j;k++){double d=mid(q,k)-mid(q,k-1);up+=std::max(0.,d);down+=std::max(0.,-d);var+=d*d;}x[0]=(mid(q,j)-mid(q,p))/100.;x[1]=(up-down)/(1+up+down);x[2]=sqrt(var)/100.;x[3]=log1p(j-p);x[4]=(q[j].a-q[j].b)/100.;x[5]=(q[j].a-q[j].b-q[p].a+q[p].b)/100.;x[6]=(q[j].t-q[p].t)/1000.;x[7]=(up+down)/100.;int z=8;
 for(int ms:{50,100,250,750}){int k=j;while(k>0&&q[k].t-q[k-1].t<=2000&&q[k].t>q[j].t-ms)k--;double a=0,b=0,v=0;for(int l=k+1;l<=j;l++){double d=mid(q,l)-mid(q,l-1);a+=std::max(0.,d);b+=std::max(0.,-d);v+=d*d;}x[z++]=(mid(q,j)-mid(q,k))/100.;x[z++]=(a-b)/(1+a+b);x[z++]=sqrt(v)/100.;x[z++]=log1p(j-k);}
 }
}
