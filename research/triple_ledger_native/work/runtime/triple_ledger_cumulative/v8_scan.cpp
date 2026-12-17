#define AOVL8_SCAN_LIBRARY
#define main legacy_main
#include "original_v6/replay.cpp"
#undef main
struct Q{int64_t t;int32_t b,a;};static_assert(sizeof(Q)==16);
struct Grade{int32_t valid,y[2];};
Grade peak(const vector<Q>&q,int f){Grade g{0,{-100000,-100000}};if(f<1||f>=int(q.size()))return g;int k=f+1;int64_t gap=0;for(;k<int(q.size())&&q[k].t<=q[f].t+30000;k++){gap=max(gap,q[k].t-q[k-1].t);g.y[0]=max(g.y[0],q[k].b-q[f].a-2);g.y[1]=max(g.y[1],q[f].b-q[k].a-2);}if(k<int(q.size()))g.valid= k>f+1&&max(gap,q[k].t-q[k-1].t)<=2000;return g;}
constexpr int F=72;
void path(const vector<Q>&q,int d,float*out){for(int n:{8,32,128,512}){int l=max(0,d-n);for(int side=0;side<2;side++){auto p=[&](int i){return side?-double(q[i].a):double(q[i].b);};double lo=p(l),hi=lo,rv=0,pos=0,neg=0,weighted=0;int ilo=l,ihi=l,up=0,down=0,rev=0,oldsign=0;for(int j=l+1;j<=d;j++){double v=p(j),dx=v-p(j-1);if(v<lo){lo=v;ilo=j;}if(v>hi){hi=v;ihi=j;}rv+=dx*dx;pos+=max(dx,0.);neg+=max(-dx,0.);int sign=(dx>0)-(dx<0);if(sign){up+=sign>0;down+=sign<0;rev+=(oldsign<0&&sign>0);oldsign=sign;}weighted+=dx*double(j-l)/max(1,d-l);}
 double den=1+sqrt(rv)+q[d].a-q[d].b,span=max(1,d-l);*out++=(p(d)-lo)/den;*out++=(hi-p(d))/den;*out++=(p(d)-p(l))/den;*out++=(pos-neg)/(1+pos+neg);*out++=weighted/den;*out++=double(d-ilo)/span;*out++=double(ihi-ilo)/span;*out++=rev/(1.+up+down);*out++=log1p(double(q[d].t-q[l].t))/10.;}}
}

#ifndef AOVL8_SCAN_LIBRARY
int main(int argc,char**argv){if(argc<4||argc>5)return 2;auto r=load<Row>(argv[1]);auto q=load<Q>(argv[2]);if(argc==5)r.resize(min(r.size(),size_t(stoull(argv[4]))));ofstream f(string(argv[3])+".feat",ios::binary),g(string(argv[3])+".stress",ios::binary);array<float,F>x{};for(auto&z:r){int d=z.f-1;if(d<0||z.f>=int(q.size())||q[d].t!=z.dt||q[z.f].t!=z.t)throw runtime_error("alignment");path(q,d,x.data());f.write((char*)x.data(),sizeof(x));auto base=peak(q,z.f);if(base.valid!=z.valid||(base.valid&&(base.y[0]!=z.y[0]||base.y[1]!=z.y[1])))throw runtime_error("base oracle mismatch");for(int delay:{100,250,500}){auto it=lower_bound(q.begin()+z.f,q.end(),z.dt+delay,[](const Q&a,int64_t t){return a.t<t;});int k=it-q.begin();auto p=peak(q,k);if(k>=int(q.size())||q[k].t-z.dt>2000)p.valid=0;g.write((char*)&p,sizeof(p));}}cout<<r.size()<<" paths exact; "<<F<<" features\n";return !(f&&g);}

#endif

extern "C" int aovl8_event_received(const Q*q,int n,float*x){try{if(!q||n<=0||!x)return 0;vector<Q>v(q,q+n);path(v,n-1,x);return 1;}catch(...){return 0;}}
extern "C" int aovl8_peak_received(const Q*q,int n,int f,int32_t*x){try{if(!q||!x||f<1||f>=n||q[n-1].t<=q[f].t+30000)return 0;vector<Q>v(q,q+n);auto g=peak(v,f);x[0]=g.valid;x[1]=g.y[0];x[2]=g.y[1];return 1;}catch(...){return 0;}}
