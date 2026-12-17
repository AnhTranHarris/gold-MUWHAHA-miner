#define AOVL8_SCAN_LIBRARY
#include "v8_scan_original.cpp"
// 8 clocks x 8 consecutive segments x (bid increment, ask increment, activity).
// 8 clocks x 16 convolution pooling terms, plus 2 x 25 exact transition frequencies.
constexpr int SH=192,CV=128,GR=50,D=SH+CV+GR;
void trajectory(const vector<Q>&q,int d,float*out){
 int clk[8]={16,64,256,1024,500,5000,30000,180000};
 int kernels[4][3]={{-1,0,1},{1,-2,1},{1,1,-2},{-2,1,1}};
 for(int k=0;k<8;k++){
  int ix[9];for(int j=0;j<9;j++){
   if(k<4)ix[j]=max(0,d-clk[k]*(8-j)/8);
   else {int64_t target=q[d].t-int64_t(clk[k])*(8-j)/8; auto it=upper_bound(q.begin(),q.begin()+d+1,target,[](int64_t t,const Q&v){return t<v.t;});ix[j]=max(0,int(it-q.begin())-1);}
  }ix[8]=d;double b[8],a[8],rv=0;for(int j=0;j<8;j++){b[j]=double(q[ix[j+1]].b)-q[ix[j]].b;a[j]=double(q[ix[j+1]].a)-q[ix[j]].a;rv+=b[j]*b[j]+a[j]*a[j];}
  double norm=1+sqrt(rv)+q[d].a-q[d].b;for(int j=0;j<8;j++){b[j]/=norm;a[j]/=norm;int i=k*24+j*3;out[i]=b[j];out[i+1]=a[j];out[i+2]=k<4?log1p(double(q[ix[j+1]].t-q[ix[j]].t))/12:log1p(double(ix[j+1]-ix[j]))/8;}
  int i=SH+k*16;for(int s=0;s<2;s++){auto *v=s?a:b;for(auto &ker:kernels){double mx=-1e9;int pos=0;for(int j=0;j<6;j++){double r=ker[0]*v[j]+ker[1]*v[j+1]+ker[2]*v[j+2];mx=max(mx,r);pos+=r>0;}out[i++]=mx;out[i++]=pos/6.;}}
 }
 auto state=[&](int j){int64_t b=int64_t(q[j].b)-q[j-1].b,a=int64_t(q[j].a)-q[j-1].a,m=b+a,sp=a-b;return m==0?4:(m>0?0:2)+(sp>0);};
 for(int k=0;k<2;k++){int l=max(1,d-(k?256:64)+1);float *p=out+SH+CV+k*25;fill(p,p+25,0.f);for(int j=l+1;j<=d;j++)p[5*state(j-1)+state(j)]++;for(int j=0;j<25;j++)p[j]/=max(1,d-l);}
}
extern "C" int aovl11_event_received(const Q*q,int n,float*x){try{if(!q||n<=0||!x)return 0;vector<Q>v(q,q+n);trajectory(v,n-1,x);return 1;}catch(...){return 0;}}

extern "C" int aovl11_peak_received(const Q*q,int n,int f,int32_t*x){try{if(!q||!x||f<1||f>=n||q[n-1].t<=q[f].t+30000)return 0;vector<Q>v(q,q+n);auto g=peak(v,f);x[0]=g.valid;x[1]=g.y[0];x[2]=g.y[1];return 1;}catch(...){return 0;}}
