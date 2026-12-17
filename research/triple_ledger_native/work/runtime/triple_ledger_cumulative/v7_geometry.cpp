#define main oldmain
#include "original_v6/replay.cpp"
#undef main
struct Q {int64_t t; int32_t b,a;};
static_assert(sizeof(Q)==16);
constexpr int F=24, W=8, N=F*W;
// As-of time samples never go past the decision ordinal. Last window is event-time.
void features(const vector<Q>&q,int d,float*o){
 const int win[]={250,1000,5000,15000,45000,180000,420000};
 for(int w=0;w<W;w++){
  array<int,33> idx{};idx[32]=d;auto cur=q[d];
  for(int i=0;i<32;i++){
   if(w==7)idx[i]=max(0,d-(32-i)*2);
   else {int64_t t=cur.t-int64_t(win[w])*(32-i)/32;auto it=upper_bound(q.begin(),q.begin()+d+1,t,[](int64_t t,const Q&x){return t<x.t;});idx[i]=it==q.begin()?0:int(it-q.begin()-1);}
  }
  double lo[2]={1e30,1e30},hi[2]={-1e30,-1e30},rv[2]{},absd[2]{},sum[2]{},reversal[2]{},last[2]{},corr[2]{},old[2]{},span[2]{};int il[2]{},ih[2]{};double spr=0;
  for(int j=0;j<=32;j++){
   auto z=q[idx[j]];double x[2]={double(z.b),-double(z.a)};double prev[2]={double(q[idx[max(0,j-1)]].b),-double(q[idx[max(0,j-1)]].a)};spr+=z.a-z.b;
   for(int s=0;s<2;s++){if(x[s]<lo[s]){lo[s]=x[s];il[s]=j;}if(x[s]>hi[s]){hi[s]=x[s];ih[s]=j;}double dx=x[s]-prev[s];rv[s]+=dx*dx;absd[s]+=abs(dx);sum[s]+=dx;corr[s]+=last[s]*dx;if(last[s]<0&&dx>0)reversal[s]+=min(-last[s],dx);last[s]=dx;if(j<17)old[s]+=dx;else span[s]+=dx;}
  }
  for(int s=0;s<2;s++){
   double x=s?-double(cur.a):double(cur.b);double range=hi[s]-lo[s],den=1+sqrt(rv[s])+max(0,cur.a-cur.b);double band=max(1.,range*.15);int count=0,tests=0;bool below=false;double path=0;
   for(int j=0;j<=32;j++){double z=s?-double(q[idx[j]].a):double(q[idx[j]].b);bool near=z<=lo[s]+band;count+=near;if(near&&!below)tests++;below=near;path+=(z-x)/den;}
   *o++=sum[s]/den;*o++=(x-lo[s])/(1+range);*o++=(hi[s]-x)/den;*o++=(32-il[s])/32.;*o++=(ih[s]-il[s])/32.;*o++=(span[s]-old[s])/den;*o++=reversal[s]/(1+absd[s]);*o++=corr[s]/(1+rv[s]);*o++=count/33.;*o++=tests/33.;*o++=path/33.;*o++=log1p(range)/(1+log1p(spr/33.));
  }
 }
}
int v7_original_geometry_main(int argc,char**argv){if(argc!=4&&argc!=5)return 2;auto r=load<Row>(argv[1]);auto q=load<Q>(argv[2]);if(argc==5)r.resize(min(r.size(),size_t(stoll(argv[4]))));ofstream f(argv[3],ios::binary);array<float,N>x{};for(auto&z:r){if(z.f<1||z.f>=int(q.size())||q[z.f-1].t!=z.dt||q[z.f].t!=z.t)throw runtime_error("alignment");features(q,z.f-1,x.data());f.write((char*)x.data(),sizeof(x));}cout<<r.size()<<" rows "<<N<<" geometry features\n";return !f;}

extern "C" int aovl7_geometry_received(const Q*q,int n,float*x){try{if(!q||n<=0||!x)return 0;vector<Q>v(q,q+n);features(v,n-1,x);return 1;}catch(...){return 0;}}
