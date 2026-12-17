#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
namespace v10 {
struct Cell{int64_t last=-1;double n[2]{},res[2]{},vn=0,vr=0;void decay(int64_t t,double h){double k=last<0?1.:exp2(-double(t-last)/h);for(int s=0;s<2;s++){n[s]*=k;res[s]*=k;}vn*=k;vr*=k;last=t;}};
// x columns: side scores 0,1; estimated win 2,3; signed sell advantage 4;
// learned competing-opportunity pressure 5; side-specific location advantage 6,7.
// labels are read ONLY for selected trades after fill+32s, and never for admission otherwise.
struct State{array<array<Cell,263>,2> mem{};int64_t slots[3]={-1,-1,-1};int j=0,count=0,done=0;double ema=0.,prior=0.;int64_t prev=0;vector<int8_t>out;};
int step(State*state,int n,const int64_t*dt,const int64_t*t,const int32_t*group,const int8_t*base,const int8_t*parent,const float*x,const int32_t*y,const int32_t*valid,double threshold,int type,int stride){
 if(n<=0||n!=state->done+1)return -10;auto&mem=state->mem;auto&slots=state->slots;auto&j=state->j;auto&count=state->count;auto&ema=state->ema;auto&prior=state->prior;auto&prev=state->prev;auto&out=state->out;if(!state->done)prev=dt[0];out.push_back(-1);
 for(int i=state->done;i<n;i++){out[i]=-1;const float*p=x+stride*i;int s=base[i];if(s<0||s>1)return -1;int free=0,k0=-1;for(int k=0;k<3;k++)if(slots[k]<dt[i]){free++;if(k0<0)k0=k;}
 if(type>=5){while(j<i&&t[j]+32000<=dt[i]){if(out[j]>=0&&valid[j]){int a=out[j],b=y[2*j+1]>y[2*j];for(int h=0;h<2;h++){int g=group[5*j+1+h];if(g<0||g>=263)return -2;auto&c=mem[h][g];c.decay(dt[i],h?7200000.:1800000.);c.n[a]++;c.res[a]+=(y[2*j+a]>0)-x[stride*j+2+a];if(y[2*j+b]>0&&y[2*j]!=y[2*j+1]){c.vn++;c.vr+=(2*b-1)*tanh(abs(double(y[2*j+1])-y[2*j])/100.);}}}j++;}}
 double correction[2]={},vcor=0.;if(type>=5){for(int h=0;h<2;h++){int g=group[5*i+1+h];if(g<0||g>=263)return -2;auto&c=mem[h][g];c.decay(dt[i],h?7200000.:1800000.);for(int a=0;a<2;a++)correction[a]+=.5*c.res[a]/(c.n[a]+40);vcor+=.5*c.vr/(c.vn+60);}}
 double d=p[4]+.50*(correction[1]-correction[0])+.10*vcor;
 if(type>=4&&abs(d)>.07)s=d>0;
 double sc=p[s]; // recompute admission using the FINAL proposed side, never previous-side opportunity.
 if(type==2||type==6){double congestion=(3-free)/3.;sc-=.13*congestion*max(0.,double(p[5])-(sc-.35)*1.5);}
 if(type==3||type==6){double now=p[s];sc+=.05*p[6+s]+.12*(now-prior);}
 if(type>=5)sc+=.28*correction[s];
 double k=exp(-max(0.,double(dt[i]-prev))/30000.);if(i==0){prior=p[s];ema=0.;}else{prior=k*prior+(1-k)*p[s];ema=k*ema+(1-k)*(3-free)/3.;}prev=dt[i];
 if(type==7){if(parent[i]>=0){out[i]=s;count++;}continue;}
 if(free==0||sc<threshold)continue;
 if(t[i]-dt[i]>2000){slots[k0]=dt[i]+2000;continue;}out[i]=s;slots[k0]=t[i]+30000;count++;
 }state->done=n;return out.back();}

}
namespace v11 {
struct Admission{array<int64_t,3> slot{-1,-1,-1};int done=0;};
int admission(Admission*state,int n,const int64_t*dt,const int64_t*t,const int8_t*side,const float*score,double threshold,int stride){
 if(n!=state->done+1)return -10;auto&slot=state->slot;int count=0;int8_t out[1];
 for(int i=state->done;i<n;i++){out[0]=-1;int s=side[i];if(s<0||s>1||!isfinite(score[stride*i+s]))return -1;int k=0;while(k<3&&slot[k]>=dt[i])k++;if(k==3||score[stride*i+s]<threshold)continue;if(t[i]-dt[i]>2000){slot[k]=dt[i]+2000;continue;}slot[k]=t[i]+30000;out[0]=s;count++;}state->done=n;return out[0];
}
// A new online learner: hashed coarse trajectory cells, selected actual book + unique-positive perfect book.
// Fully matured observations only. Independent side residuals, never update from skipped probes.
struct Cell{int64_t last=-1;double n[2]{},w[2]{},u[2]{},vn=0,vr=0;void decay(int64_t t,double half){double e=last<0?1:exp2(-double(t-last)/half);for(int i=0;i<2;i++){n[i]*=e;w[i]*=e;u[i]*=e;}vn*=e;vr*=e;last=t;}};
struct State{array<array<Cell,256>,4> book{};array<int64_t,3> slot{-1,-1,-1};int j=0,count=0,done=0;vector<int8_t>out;};
int adaptive(State*state,int n,const int64_t*dt,const int64_t*t,const int8_t*base,const int8_t*parent,const float*score,const float*win,const float*cash,const float*adv,const uint16_t*code,const int32_t*y,const int32_t*valid,double threshold,double flip,int matched,int stride){
 if(n!=state->done+1)return -10;auto&book=state->book;auto&slot=state->slot;auto&j=state->j;auto&count=state->count;auto&out=state->out;out.push_back(-1);
 for(int i=state->done;i<n;i++){out[i]=-1;while(j<i&&t[j]+32000<=dt[i]){int s=out[j];if(s>=0&&valid[j]){int b=y[2*j+1]>y[2*j];for(int h=0;h<4;h++){auto&c=book[h][code[4*j+h]];c.decay(dt[i],h<2?1800000.:7200000.);c.n[s]++;c.w[s]+=(y[2*j+s]>0)-win[stride*j+s];c.u[s]+=asinh(y[2*j+s]/100.)-cash[stride*j+s];if(y[2*j+b]>0&&y[2*j]!=y[2*j+1]){c.vn++;c.vr+=(2*b-1)*tanh(abs(double(y[2*j+1])-y[2*j])/100.);}}}j++;}
 double w[2]{},u[2]{},v=0;for(int h=0;h<4;h++){auto&c=book[h][code[4*i+h]];c.decay(dt[i],h<2?1800000.:7200000.);for(int s=0;s<2;s++){w[s]+=.25*c.w[s]/(c.n[s]+24.);u[s]+=.25*c.u[s]/(c.n[s]+24.);}v+=.25*c.vr/(c.vn+40.);}
 int s=base[i];double d=adv[stride*i]+.45*(w[1]-w[0])+.12*tanh(u[1]-u[0])+.12*v;if((s==0?d:-d)>flip)s=1-s;
 if(matched){if(parent[i]>=0){out[i]=s;count++;}continue;}int k=0;while(k<3&&slot[k]>=dt[i])k++;if(k==3||score[stride*i+s]+.12*w[s]+.03*tanh(u[s])<threshold)continue;if(t[i]-dt[i]>2000){slot[k]=dt[i]+2000;continue;}slot[k]=t[i]+30000;out[i]=s;count++;
 }state->done=n;return out.back();
}

}
extern "C" {
void* route_create(int kind){if(kind==10)return new v10::State();if(kind==11)return new v11::Admission();if(kind==12)return new v11::State();return nullptr;}
void route_free(void*p,int kind){if(kind==10)delete static_cast<v10::State*>(p);else if(kind==11)delete static_cast<v11::Admission*>(p);else if(kind==12)delete static_cast<v11::State*>(p);}
int route10_next(void*st,int n,const int64_t*dt,const int64_t*t,const int32_t*g,const int8_t*bs,const int8_t*pa,const float*x,const int32_t*y,const int32_t*valid,double threshold,int type,int stride){auto* z=static_cast<v10::State*>(st);if(z->done>=n)return -10;for(int i=z->done+1;i<n;++i){int v=v10::step(z,i,dt,t,g,bs,pa,x,y,valid,threshold,type,stride);if(v< -1)return v;}auto shadow=*z;return v10::step(&shadow,n,dt,t,g,bs,pa,x,y,valid,threshold,type,stride);}
int route11_next(void*st,int n,const int64_t*dt,const int64_t*t,const int8_t*s,const float*x,double threshold,int stride){auto* z=static_cast<v11::Admission*>(st);if(z->done>=n)return -10;for(int i=z->done+1;i<n;++i){int v=v11::admission(z,i,dt,t,s,x,threshold,stride);if(v< -1)return v;}auto shadow=*z;return v11::admission(&shadow,n,dt,t,s,x,threshold,stride);}
int adaptive11_next(void*st,int n,const int64_t*dt,const int64_t*t,const int8_t*base,const int8_t*parent,const float*score,const float*win,const float*cash,const float*adv,const uint16_t*code,const int32_t*y,const int32_t*valid,double threshold,double flip,int matched,int stride){auto* z=static_cast<v11::State*>(st);if(z->done>=n)return -10;for(int i=z->done+1;i<n;++i){int v=v11::adaptive(z,i,dt,t,base,parent,score,win,cash,adv,code,y,valid,threshold,flip,matched,stride);if(v< -1)return v;}auto shadow=*z;return v11::adaptive(&shadow,n,dt,t,base,parent,score,win,cash,adv,code,y,valid,threshold,flip,matched,stride);}
}
