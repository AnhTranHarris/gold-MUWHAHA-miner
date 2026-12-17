#define AOVL8_SCAN_LIBRARY
#include "../AOVL30_v8/scan.cpp"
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
int main(int argc,char**argv){if(argc!=4)return 2;auto r=load<Row>(argv[1]);auto q=load<Q>(argv[2]);ofstream a(string(argv[3])+".feat",ios::binary),b(string(argv[3])+".label",ios::binary);array<float,NF10>x{};array<int32_t,NL10>y{};size_t strict=0,qa=0;for(size_t i=0;i<r.size();i++){auto&z=r[i];int d=z.f-1;if(d<0||z.f>=int(q.size())||q[d].t!=z.dt||q[z.f].t!=z.t)throw runtime_error("align");features10(q,d,x.data());labels10(q,z.f,y.data());if(z.valid){if(y[0]!=z.y[0]||y[6]!=z.y[1])throw runtime_error("peak");strict++;}if(i%1000==0){int l=max(0,d-1024);vector<Q>p(q.begin()+l,q.begin()+d+1);array<float,NF10>test{};features10(p,p.size()-1,test.data());for(int k=0;k<NF10;k++)if(abs(x[k]-test[k])>1e-6)throw runtime_error("prefix");qa+=NF10;}a.write((char*)x.data(),sizeof(x));b.write((char*)y.data(),sizeof(y));}cout<<r.size()<<","<<strict<<","<<q.size()<<","<<qa<<endl;return !(a&&b);}
