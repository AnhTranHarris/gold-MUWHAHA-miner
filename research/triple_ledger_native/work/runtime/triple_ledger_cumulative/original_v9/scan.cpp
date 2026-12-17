#define AOVL8_SCAN_LIBRARY
#include "../AOVL30_v8/scan.cpp"
constexpr int NF=64;
void features(const vector<Q>&q,int d,float*o){
 for(int n:{8,32,128,512}){int l=max(0,d-n);for(int s=0;s<2;s++){
 auto entry=[&](int j){return s?-double(q[j].b):double(q[j].a);};
 auto exit=[&](int j){return s?-double(q[j].a):double(q[j].b);};
 double a=entry(d),mn=entry(l),mx=mn,rv=0,sp=0,lag=0,occ=0,rev=0;int minidx=l;int prev=0;
 for(int j=l+1;j<=d;j++){double e=entry(j),dx=e-entry(j-1),dy=exit(j)-exit(j-1);if(e<mn){mn=e;minidx=j;}mx=max(mx,e);rv+=dx*dx;sp+=q[j].a-q[j].b;lag+=dx*(j>l+1?exit(j-1)-exit(j-2):0)-dy*(j>l+1?entry(j-1)-entry(j-2):0);occ+=e<=a;int sign=(dx>0)-(dx<0);if(sign){rev+=prev&&prev!=sign;prev=sign;}}
 double den=1+sqrt(rv)+q[d].a-q[d].b,sz=max(1,d-l);*o++=(a-mn)/den;*o++=(mx-a)/den;*o++=(a-entry(l))/den;*o++=double(d-minidx)/sz;*o++=occ/sz;*o++=lag/(den*den);*o++=(sp/sz-(q[d].a-q[d].b))/den;*o++=rev/sz;
 }}
}
// Future teaching labels only: peak cents, positive milliseconds, >20 cents milliseconds, first positive ms.
void outcomes(const vector<Q>&q,int f,int32_t*o){int end=f+1;int64_t horizon=q[f].t+30000;int32_t p[2]={-100000,-100000},dur[2]={},margin[2]={},first[2]={30001,30001};
 for(;end<int(q.size())&&q[end].t<=horizon;end++){int y[2]={q[end].b-q[f].a-2,q[f].b-q[end].a-2};int64_t dt=end+1<int(q.size())?max(int64_t(0),min(horizon,q[end+1].t)-q[end].t):0;for(int s=0;s<2;s++){p[s]=max(p[s],y[s]);if(y[s]>0){dur[s]+=dt;first[s]=min(first[s],int32_t(q[end].t-q[f].t));}if(y[s]>20)margin[s]+=dt;}}
 for(int s=0;s<2;s++){*o++=p[s];*o++=dur[s];*o++=margin[s];*o++=first[s];}}
#ifndef AOVL9_SCAN_LIBRARY
int main(int argc,char**argv){if(argc!=4)return 2;auto r=load<Row>(argv[1]);auto q=load<Q>(argv[2]);ofstream feat(string(argv[3])+".feat",ios::binary),labels(string(argv[3])+".path",ios::binary);array<float,NF>x{};array<int32_t,8>y{};size_t strict=0;for(auto&z:r){int d=z.f-1;if(d<0||z.f>=int(q.size())||q[d].t!=z.dt||q[z.f].t!=z.t)throw runtime_error("alignment");features(q,d,x.data());outcomes(q,z.f,y.data());if(z.valid){if(y[0]!=z.y[0]||y[4]!=z.y[1])throw runtime_error("peak mismatch");strict++;}feat.write((char*)x.data(),sizeof(x));labels.write((char*)y.data(),sizeof(y));}cout<<r.size()<<","<<strict<<","<<q.size()<<endl;return !(feat&&labels);}
#endif
