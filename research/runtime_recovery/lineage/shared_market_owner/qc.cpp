#include "../reciprocal/clean_geometry.hpp"
#include "../reciprocal/inherited_geometry.hpp"
#include "../reciprocal/inherited_r123.hpp"
#include "../reciprocal/cooperative_path.hpp"
#include <dlfcn.h>
#include <cstring>
using Config=void(*)(int);using Advance=int(*)(const Q*,int,int*);using Read=int(*)(const Q*,int,float*);
using Stat=uint64_t(*)(int);
template<class T>T sym(void*h,const char*s){auto p=reinterpret_cast<T>(dlsym(h,s));if(!p)throw runtime_error(s);return p;}
struct Check{uint64_t count=0,exact=0,bad=0;double maxerr=0,maxscaled=0;void add(float a,float b,double absTol=0,double relTol=0){if(!isfinite(a)||!isfinite(b))throw runtime_error("nonfinite qc");++count;exact+=a==b;double err=abs(double(a)-b);maxerr=max(maxerr,err);maxscaled=max(maxscaled,err/(1+abs(double(a))));bad+=err>absTol+relTol*abs(double(a));}
 void print(const char*n){cout<<n<<" fields="<<count<<" exact="<<exact<<" bad="<<bad<<" max_abs="<<maxerr<<" max_scaled="<<maxscaled<<"\n";}};
int main(int argc,char**argv){if(argc!=7)return 2;Tape tape(argv[1]);auto q=tape.q+stoll(argv[2]);int n=stoi(argv[3]);auto lib=dlopen(argv[4],RTLD_NOW|RTLD_LOCAL),old=dlopen(argv[5],RTLD_NOW|RTLD_LOCAL);if(!lib||!old)throw runtime_error(dlerror());sym<Config>(lib,"rolling_config")(2);sym<Config>(old,"rolling_config")(1);
 auto feed=sym<Advance>(lib,"rolling_broad_advance");auto read=sym<Read>(lib,"rolling_broad_read"),src=sym<Read>(lib,"rolling_r2"),ref=sym<Read>(old,"rolling_r2");auto stat=sym<Stat>(lib,"rolling_shared_stat");R123Geometry base;
 ifstream tr(argv[6],ios::binary);array<int64_t,6>row{};vector<bool> candidate(n);while(tr.read((char*)row.data(),sizeof row)){if(row[0]<0||row[0]>=n)throw runtime_error("offer bounds");candidate[row[0]]=true;}
 Check common,longclock,compact_oracle,upstream,delayed,v8,v9,v10;uint64_t exact4=0,rows4=0,early4=0,max_age=0;int raw_peak=0;
 for(int i=0;i<n;i++){base.advance(q[i]);int meta[2];if(!feed(q,i+1,meta)||base.mask!=meta[0])throw runtime_error("mask");int64_t age=q[i].t-q[meta[1]].t;max_age=max(max_age,uint64_t(age));raw_peak=max(raw_peak,i-meta[1]+1);if(age>3600000)throw runtime_error("old raw quote");
  if(candidate[i]||i%37==0||i==n-1){float x[228],y[228];if(!read(q,i+1,x))throw runtime_error("broad");auto origin=base.feature();bool same=true;for(int k=0;k<228;k++){if(k>=176&&k<192){longclock.add(origin[k],x[k]);same&=origin[k]==x[k];}else common.add(origin[k],x[k]);}// Independent offline oracle: discard only the bucket cut by the 4h
   // frontier, then reconstruct the exact aggregate over the surviving interval.
   int l=base.base;if(l>0&&q[l-1].t/5000==q[l].t/5000){auto bucket=q[l].t/5000;while(l<i&&q[l].t/5000==bucket)++l;}
   if(q[l].t<q[i].t-14400000)throw runtime_error("4h boundary");
   const auto&first=base.get(l);array<double,10>v4{};for(int k=0;k<10;k++)v4[k]=base.cum[k]-first.sum[k];
   auto z=q[i];double db=z.b-first.q.b,da=z.a-first.q.a;
   double area=v4[6]-double(first.q.b-base.b0)*da+double(first.q.a-base.a0)*db;
   double den=1+sqrt(max(0.,v4[0]+v4[1]+v4[2]+v4[3]));
   int bl=z.b,bh=z.b,al=z.a,ah=z.a;for(int j=l;j<=i;j++){bl=min(bl,q[j].b);bh=max(bh,q[j].b);al=min(al,q[j].a);ah=max(ah,q[j].a);}
   float h[16];h[0]=db;h[1]=da;for(int k=0;k<4;k++)h[2+k]=log1p(max(0.,v4[k]));h[6]=db/(1+v4[4]);h[7]=da/(1+v4[5]);h[8]=float(z.b-bl)/max(1,bh-bl);h[9]=float(z.a-al)/max(1,ah-al);h[10]=log1p(i-l);h[11]=(v4[7]+first.q.a-first.q.b)/(i-l+1);h[12]=area/(den*den);h[13]=v4[8]/(den*den);h[14]=log1p(bh-bl);h[15]=double(z.t-first.q.t)/14400000;
   for(int k=0;k<16;k++)compact_oracle.add(h[k],x[176+k]);
   ++rows4;exact4+=same;if(q[i].t-q[0].t<=14400000){if(!same)throw runtime_error("early long window mismatch");++early4;}
   if(!src(q,i+1,x)||!ref(q,i+1,y))throw runtime_error("source");for(int k=0;k<228;k++)upstream.add(y[k],x[k]);
   if(i>=3){if(!src(q,i-1,x)||!ref(q,i-1,y))throw runtime_error("delayed");for(int k=0;k<228;k++)delayed.add(y[k],x[k]);}
   auto v=span<const Q>(q+meta[1],i-meta[1]+1);int d=v.size()-1;float a[196],b[196];inherited_V8::path(v,d,a);inherited_V9::features(v,d,a+72);inherited_V10::features10(v,d,a+136);cooperative_path::features(v,d,b,b+72,b+136);
   for(int k=0;k<196;k++){auto&c=k<72?v8:k<136?v9:v10;c.add(a[k],b[k],2e-6,2e-6);}
  }
 }
 common.print("broad_common");longclock.print("broad_4h");compact_oracle.print("compact_4h_oracle");upstream.print("source");delayed.print("delayed_source");v8.print("V8");v9.print("V9");v10.print("V10");
 cout<<"long_window_rows="<<rows4<<" exact_rows="<<exact4<<" pre4h_rows="<<early4<<" largest_raw_age_ms="<<max_age<<" peak_raw_rows="<<raw_peak<<" legacy_peak_raw_rows="<<base.peakQuotes<<" peak_summary="<<stat(3)<<" summary_bytes="<<stat(7)<<" raw_row_bytes="<<stat(8)<<"\n";
 return common.bad||compact_oracle.bad||upstream.bad||delayed.bad||v8.bad||v9.bad||v10.bad;
}
