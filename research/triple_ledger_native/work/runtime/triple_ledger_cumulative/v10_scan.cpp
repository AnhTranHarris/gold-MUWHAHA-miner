#define AOVL8_SCAN_LIBRARY
#include "v8_scan_original.cpp"
constexpr int NF10=60, NL10=12;
void features10(const vector<Q>&q,int d,float*o){
 for(int n:{16,64,256,1024}){
  int l=max(0,d-n);double B=0,A=0,T=0,ba=0,bt=0,at=0,rvb=0,rva=0,up=0,down=0,sc=0,ep=0,em=0,lo=0,hi=0;int runs=0,prev=0;
  double span=max(1.,double(q[d].t-q[l].t));
  for(int j=l+1;j<=d;j++){double db=double(q[j].b)-q[j-1].b,da=double(q[j].a)-q[j-1].a,dt=(q[j].t-q[j-1].t)/span;ba+=B*da-A*db;bt+=B*dt-T*db;at+=A*dt-T*da;B+=db;A+=da;T+=dt;rvb+=db*db;rva+=da*da;double m=(db+da)*.5;up+=max(0.,m);down+=max(0.,-m);sc+=abs(da-db);ep+=db>0&&da<=0;em+=da<0&&db>=0;lo=min(lo,(B+A)*.5);hi=max(hi,(B+A)*.5);int sig=(m>0)-(m<0);if(sig){runs+=prev&&sig!=prev;prev=sig;}}
  double z=1+sqrt(rvb+rva)+q[d].a-q[d].b,k=max(1,d-l),m=(B+A)*.5;
  *o++=B/z;*o++=A/z;*o++=ba/(z*z);*o++=bt/z;*o++=at/z;*o++=log1p(span)/12;*o++=(up-down)/(1+up+down);*o++=sc/z;*o++=ep/k;*o++=em/k;*o++=(m-lo)/z;*o++=(hi-m)/z;*o++=runs/k;*o++=(rvb-rva)/(1+rvb+rva);*o++=log1p(up+down)/8;
 }
}
// Labels only. Peak, worst before peak, longest positive episode, time-weighted positive area,
// excess above 20 cents, time to peak. Never used in feature vector.
void labels10(const vector<Q>&q,int f,int32_t*o){int end=f+1;int64_t h=q[f].t+30000;int pk[2]={-100000,-100000},lo[2]={0,0},pre[2]={0,0},len[2]={0,0},run[2]={0,0},tm[2]={};double area[2]={},ex[2]={};for(;end<int(q.size())&&q[end].t<=h;end++){
 int y[2]={q[end].b-q[f].a-2,q[f].b-q[end].a-2};int dt=end+1<int(q.size())?max(int64_t(0),min(h,q[end+1].t)-q[end].t):0;
 for(int s=0;s<2;s++){lo[s]=min(lo[s],y[s]);if(y[s]>pk[s]){pk[s]=y[s];pre[s]=lo[s];tm[s]=q[end].t-q[f].t;}run[s]=y[s]>0?run[s]+dt:0;len[s]=max(len[s],run[s]);area[s]+=double(max(0,y[s]))*dt;ex[s]+=double(max(0,y[s]-20))*dt;}}
 for(int s=0;s<2;s++){*o++=pk[s];*o++=pre[s];*o++=len[s];*o++=int(round(area[s]/30000));*o++=int(round(ex[s]/30000));*o++=tm[s];}}

struct Pref{int64_t spread=0,gap=0;int32_t a=0,b=0,c=0,last=-1;};

static void continuity10(const vector<Q>&q,int d,float*out){vector<Pref>p(q.size()+1);for(size_t j=0;j<q.size();j++){p[j+1]=p[j];auto&z=p[j+1];z.spread+=q[j].a-q[j].b;if(j){auto dt=q[j].t-q[j-1].t;z.a+=dt>250;z.b+=dt>1000;z.c+=dt>2000;z.gap+=max(int64_t(0),dt-250);if(dt>2000)z.last=j;}}array<float,34>x{};int k=0;for(int h:{1000,5000,30000,120000,300000}){int l=lower_bound(q.begin(),q.begin()+d+1,q[d].t-h,[](const Q&v,int64_t t){return v.t<t;})-q.begin();auto&a=p[d+1];auto&b=p[l+1];double n=max(1,d-l);x[k++]=log1p(d-l)/10.;x[k++]=double(a.a-b.a)/n;x[k++]=double(a.b-b.b)/n;x[k++]=double(a.c-b.c)/n;x[k++]=log1p(double(a.gap-b.gap)/h);x[k++]=log1p(double(a.spread-p[l].spread)/(d-l+1))/5.;}x[k++]=p[d+1].last<0?1.:min(1.,log1p(double(q[d].t-q[p[d+1].last].t))/16.);x[k++]=log1p(d?double(q[d].t-q[d-1].t):0.)/12.;double ph=2*acos(-1.)*(q[d].t%86400000)/86400000.;x[k++]=sin(ph);x[k++]=cos(ph);std::copy(x.begin(),x.end(),out);}
extern "C" int aovl10_event_received(const Q*q,int n,float*x){try{if(!q||n<=0||!x)return 0;vector<Q>v(q,q+n);features10(v,n-1,x);continuity10(v,n-1,x+60);return 1;}catch(...){return 0;}}
extern "C" int aovl10_path_received(const Q*q,int n,int f,int32_t*x){try{if(!q||!x||f<1||f>=n||q[n-1].t<=q[f].t+30000)return 0;vector<Q>v(q,q+n);labels10(v,f,x);return 1;}catch(...){return 0;}}
