#include <algorithm>
#include <cstdint>
#include <cmath>
#include <array>
#include <vector>
using namespace std;
// Admission has no oracle labels or future-coverage input. Fill status can reserve a slot but never select direction.
extern "C" int admission(int n,const int64_t*dt,const int64_t*t,const int8_t*side,const float*score,double threshold,int8_t*out){
 array<int64_t,3> slot{-1,-1,-1};int count=0;
 for(int i=0;i<n;i++){out[i]=-1;int s=side[i];if(s<0||s>1||!isfinite(score[2*i+s]))return -1;int k=0;while(k<3&&slot[k]>=dt[i])k++;if(k==3||score[2*i+s]<threshold)continue;if(t[i]-dt[i]>2000){slot[k]=dt[i]+2000;continue;}slot[k]=t[i]+30000;out[i]=s;count++;}return count;
}
// A new online learner: hashed coarse trajectory cells, selected actual book + unique-positive perfect book.
// Fully matured observations only. Independent side residuals, never update from skipped probes.
struct Cell{int64_t last=-1;double n[2]{},w[2]{},u[2]{},vn=0,vr=0;void decay(int64_t t,double half){double e=last<0?1:exp2(-double(t-last)/half);for(int i=0;i<2;i++){n[i]*=e;w[i]*=e;u[i]*=e;}vn*=e;vr*=e;last=t;}};
extern "C" int adaptive(int n,const int64_t*dt,const int64_t*t,const int8_t*base,const int8_t*parent,const float*score,const float*win,const float*cash,const float*adv,const uint16_t*code,const int32_t*y,const int32_t*valid,double threshold,double flip,int matched,int8_t*out){
 array<array<Cell,256>,4> book{};array<int64_t,3> slot{-1,-1,-1};int j=0,count=0;
 for(int i=0;i<n;i++){out[i]=-1;while(j<i&&t[j]+32000<=dt[i]){int s=out[j];if(s>=0&&valid[j]){int b=y[2*j+1]>y[2*j];for(int h=0;h<4;h++){auto&c=book[h][code[4*j+h]];c.decay(dt[i],h<2?1800000.:7200000.);c.n[s]++;c.w[s]+=(y[2*j+s]>0)-win[2*j+s];c.u[s]+=asinh(y[2*j+s]/100.)-cash[2*j+s];if(y[2*j+b]>0&&y[2*j]!=y[2*j+1]){c.vn++;c.vr+=(2*b-1)*tanh(abs(double(y[2*j+1])-y[2*j])/100.);}}}j++;}
 double w[2]{},u[2]{},v=0;for(int h=0;h<4;h++){auto&c=book[h][code[4*i+h]];c.decay(dt[i],h<2?1800000.:7200000.);for(int s=0;s<2;s++){w[s]+=.25*c.w[s]/(c.n[s]+24.);u[s]+=.25*c.u[s]/(c.n[s]+24.);}v+=.25*c.vr/(c.vn+40.);}
 int s=base[i];double d=adv[i]+.45*(w[1]-w[0])+.12*tanh(u[1]-u[0])+.12*v;if((s==0?d:-d)>flip)s=1-s;
 if(matched){if(parent[i]>=0){out[i]=s;count++;}continue;}int k=0;while(k<3&&slot[k]>=dt[i])k++;if(k==3||score[2*i+s]+.12*w[s]+.03*tanh(u[s])<threshold)continue;if(t[i]-dt[i]>2000){slot[k]=dt[i]+2000;continue;}slot[k]=t[i]+30000;out[i]=s;count++;
 }return count;
}
// Two chronological candidate streams, one shared capacity. No labels or future coverage in admission.
extern "C" int merge_route(int n,int m,const int32_t*nf,const int64_t*nd,const int64_t*nt,const int8_t*ns,const float*nsc,double nth,const int32_t*ef,const int64_t*ed,const int64_t*et,const int8_t*es,const float*esc,const int32_t*reason,const double*eth,int use_native,int8_t*no,int8_t*eo){
 fill(no,no+n,int8_t(-1));fill(eo,eo+m,int8_t(-1));array<int64_t,3>slot{-1,-1,-1};int i=0,j=0,c=0;
 while(i<n||j<m){bool native=j==m||(i<n&&nf[i]<=ef[j]);int64_t dt,t;int s;float sc;double th;int8_t*out;
  if(native){dt=nd[i];t=nt[i];s=ns[i];sc=nsc[2*i+s];th=use_native?nth:INFINITY;out=no+i;i++;}
  else{dt=ed[j];t=et[j];s=es[j];sc=esc[j];th=eth[reason[j]-1];out=eo+j;j++;}
  int k=0;while(k<3&&slot[k]>=dt)k++;if(k==3||sc<th)continue;if(t-dt>2000){slot[k]=dt+2000;continue;}*out=s;slot[k]=t+30000;c++;
 }return c;
}
// Event admission conditional on causal native proposal pressure and available slots.
extern "C" int merge_pressure(int n,int m,const int32_t*nf,const int64_t*nd,const int64_t*nt,const int8_t*ns,const float*nsc,double nth,const int32_t*ef,const int64_t*ed,const int64_t*et,const int8_t*es,const float*esc,const int32_t*reason,const double*eth,double penalty,int8_t*no,int8_t*eo){
 fill(no,no+n,int8_t(-1));fill(eo,eo+m,int8_t(-1));array<int64_t,3>slot{-1,-1,-1};int i=0,j=0,c=0;double pressure=0;int64_t last=0;
 while(i<n||j<m){bool native=j==m||(i<n&&nf[i]<=ef[j]);int64_t dt,t;int s;double sc,th;int8_t*out;
  if(native){dt=nd[i];t=nt[i];s=ns[i];sc=nsc[2*i+s];th=nth;out=no+i;i++;}
  else{dt=ed[j];t=et[j];s=es[j];sc=esc[j];th=eth[reason[j]-1];out=eo+j;j++;}
  if(last)pressure*=exp(-max(0.,double(dt-last))/30000.);last=dt;
  if(native&&sc>=th)pressure+=1.;int k=-1,free=0;for(int u=0;u<3;u++)if(slot[u]<dt){if(k<0)k=u;free++;}
  if(!native)sc-=penalty*(3-free)/2.*min(1.,pressure/3.);
  if(k<0||sc<th)continue;if(t-dt>2000){slot[k]=dt+2000;continue;}*out=s;slot[k]=t+30000;c++;
 }return c;
}
