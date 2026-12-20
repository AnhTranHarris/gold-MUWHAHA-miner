#pragma once
#include <span>
namespace inherited_V7{ constexpr int W=8;
void features(std::span<const Q> q,int d,float*o){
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
}
namespace inherited_V8{
void path(std::span<const Q> q,int d,float*out){for(int n:{8,32,128,512}){int l=max(0,d-n);for(int side=0;side<2;side++){auto p=[&](int i){return side?-double(q[i].a):double(q[i].b);};double lo=p(l),hi=lo,rv=0,pos=0,neg=0,weighted=0;int ilo=l,ihi=l,up=0,down=0,rev=0,oldsign=0;for(int j=l+1;j<=d;j++){double v=p(j),dx=v-p(j-1);if(v<lo){lo=v;ilo=j;}if(v>hi){hi=v;ihi=j;}rv+=dx*dx;pos+=max(dx,0.);neg+=max(-dx,0.);int sign=(dx>0)-(dx<0);if(sign){up+=sign>0;down+=sign<0;rev+=(oldsign<0&&sign>0);oldsign=sign;}weighted+=dx*double(j-l)/max(1,d-l);}
 double den=1+sqrt(rv)+q[d].a-q[d].b,span=max(1,d-l);*out++=(p(d)-lo)/den;*out++=(hi-p(d))/den;*out++=(p(d)-p(l))/den;*out++=(pos-neg)/(1+pos+neg);*out++=weighted/den;*out++=double(d-ilo)/span;*out++=double(ihi-ilo)/span;*out++=rev/(1.+up+down);*out++=log1p(double(q[d].t-q[l].t))/10.;}}
}
}
namespace inherited_V9{
void features(std::span<const Q> q,int d,float*o){
 for(int n:{8,32,128,512}){int l=max(0,d-n);for(int s=0;s<2;s++){
 auto entry=[&](int j){return s?-double(q[j].b):double(q[j].a);};
 auto exit=[&](int j){return s?-double(q[j].a):double(q[j].b);};
 double a=entry(d),mn=entry(l),mx=mn,rv=0,sp=0,lag=0,occ=0,rev=0;int minidx=l;int prev=0;
 for(int j=l+1;j<=d;j++){double e=entry(j),dx=e-entry(j-1),dy=exit(j)-exit(j-1);if(e<mn){mn=e;minidx=j;}mx=max(mx,e);rv+=dx*dx;sp+=q[j].a-q[j].b;lag+=dx*(j>l+1?exit(j-1)-exit(j-2):0)-dy*(j>l+1?entry(j-1)-entry(j-2):0);occ+=e<=a;int sign=(dx>0)-(dx<0);if(sign){rev+=prev&&prev!=sign;prev=sign;}}
 double den=1+sqrt(rv)+q[d].a-q[d].b,sz=max(1,d-l);*o++=(a-mn)/den;*o++=(mx-a)/den;*o++=(a-entry(l))/den;*o++=double(d-minidx)/sz;*o++=occ/sz;*o++=lag/(den*den);*o++=(sp/sz-(q[d].a-q[d].b))/den;*o++=rev/sz;
 }}
}
}
namespace inherited_V10{
void features10(std::span<const Q> q,int d,float*o){
 for(int n:{16,64,256,1024}){
  int l=max(0,d-n);double B=0,A=0,T=0,ba=0,bt=0,at=0,rvb=0,rva=0,up=0,down=0,sc=0,ep=0,em=0,lo=0,hi=0;int runs=0,prev=0;
  double span=max(1.,double(q[d].t-q[l].t));
  for(int j=l+1;j<=d;j++){double db=double(q[j].b)-q[j-1].b,da=double(q[j].a)-q[j-1].a,dt=(q[j].t-q[j-1].t)/span;ba+=B*da-A*db;bt+=B*dt-T*db;at+=A*dt-T*da;B+=db;A+=da;T+=dt;rvb+=db*db;rva+=da*da;double m=(db+da)*.5;up+=max(0.,m);down+=max(0.,-m);sc+=abs(da-db);ep+=db>0&&da<=0;em+=da<0&&db>=0;lo=min(lo,(B+A)*.5);hi=max(hi,(B+A)*.5);int sig=(m>0)-(m<0);if(sig){runs+=prev&&sig!=prev;prev=sig;}}
  double z=1+sqrt(rvb+rva)+q[d].a-q[d].b,k=max(1,d-l),m=(B+A)*.5;
  *o++=B/z;*o++=A/z;*o++=ba/(z*z);*o++=bt/z;*o++=at/z;*o++=log1p(span)/12;*o++=(up-down)/(1+up+down);*o++=sc/z;*o++=ep/k;*o++=em/k;*o++=(m-lo)/z;*o++=(hi-m)/z;*o++=runs/k;*o++=(rvb-rva)/(1+rvb+rva);*o++=log1p(up+down)/8;
 }
}
}
namespace inherited_V11{
constexpr int SH=192,CV=128,GR=50,D=SH+CV+GR;
void trajectory(std::span<const Q> q,int d,float*out){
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
}
namespace inherited_V15{
void feature(std::span<const Q> q,int d,float*o){for(int s=0;s<2;s++)for(int h:{32,128,512}){int l=max(0,d-h);double p[17],c[17];int ord[17];for(int k=0;k<=16;k++){ord[k]=l+(d-l)*k/16;auto &z=q[ord[k]];p[k]=s?-z.b:z.a;c[k]=s?-z.a:z.b;}int im=min_element(p,p+17)-p,ic=min_element(c,c+17)-c;double hi=*max_element(p,p+17),lo=p[im],den=1+hi-lo+q[d].a-q[d].b;double fall=0,rise=0,area=0,anti=0,post=0,pre=0,retest=0,failed=0,sp=0;int sign=0;for(int k=1;k<=16;k++){double a=p[k]-p[k-1],b=c[k]-c[k-1];fall+=max(0.,-a);rise+=max(0.,a);area+=(p[k-1]-p[0])*b-(c[k-1]-c[0])*a;anti+=a*b<0; if(k<=im)pre+=abs(a);else post+=abs(a);if(k>im&&p[k]<=lo+.15*(hi-lo))retest++;if(k>im&&a<0&&sign>0)failed++;if(a)sign=a>0?1:-1;sp+=p[k]-c[k];} *o++=(p[16]-lo)/den;*o++=(c[16]-c[ic])/den;*o++=(p[0]-lo)/den;*o++=(16-im)/16.;*o++=(im-ic)/16.;*o++=(rise-fall)/(1+rise+fall);*o++=(p[16]-lo)/(1+post);*o++=(p[0]-lo)/(1+pre);*o++=retest/16.;*o++=failed/16.;*o++=area/(den*den);*o++=anti/16.;*o++=((p[16]-c[16])-sp/16)/den;*o++=log1p(double(q[d].t-q[l].t))/12.;}}
}
namespace inherited_V16{
constexpr int NF=140;
void feature(std::span<const Q> q,int d,float*out){int k=0;const auto& last=q[d];double sp=last.a-last.b;int64_t tm=last.t;auto emit=[&](double x){out[k++]=float(x);};emit(log1p(max(0.,sp)));emit(log1p(d?max<int64_t>(0,tm-q[d-1].t):0));emit(sin(6.28318530718*(tm%86400000)/86400000.));emit(cos(6.28318530718*(tm%86400000)/86400000.));
 for(int w=0;w<8;w++){int st;if(w<4)st=max(0,d-(8<<(2*w)));else {const int ts[]={1000,5000,30000,120000};st=lower_bound(q.begin(),q.begin()+d+1,tm-ts[w-4],[](Q a,int64_t b){return a.t<b;})-q.begin();}double bb=q[st].b,aa=q[st].a,prevB=bb,prevA=aa,rvb=0,rva=0,cross=0,area=0,lagba=0,lagab=0,lastb=0,lasta=0,loB=bb,hiB=bb,loA=aa,hiA=aa;int ilB=0,ihB=0,ilA=0,ihA=0;double spSum=0,turn=0;int sign=0;for(int j=1;j<=16;j++){auto z=q[st+(int64_t)(d-st)*j/16];double b=z.b,a=z.a,db=b-prevB,da=a-prevA;rvb+=db*db;rva+=da*da;cross+=db*da;area+=(prevB-bb)*da-(prevA-aa)*db;lagba+=lastb*da;lagab+=lasta*db;lastb=db;lasta=da;prevB=b;prevA=a;if(b<loB){loB=b;ilB=j;}if(b>hiB){hiB=b;ihB=j;}if(a<loA){loA=a;ilA=j;}if(a>hiA){hiA=a;ihA=j;}spSum+=a-b;int ns=(db+da>0)-(db+da<0);if(ns){turn+=(sign!=0&&ns!=sign);sign=ns;}}
 double scale=1+sp+sqrt(rvb+rva);double denom=1+rvb+rva;emit((last.b-bb)/scale);emit((last.a-aa)/scale);emit(log1p(hiB-loB));emit(log1p(hiA-loA));emit((last.b-loB)/(1+hiB-loB));emit((hiA-last.a)/(1+hiA-loA));emit((ihB-ilB)/16.);emit((ihA-ilA)/16.);emit(area/denom);emit((lagba-lagab)/denom);emit(cross/denom);emit(log1p(rvb+rva));emit((sp-spSum/16)/(1+spSum/16));emit(turn/16.);emit(log1p(tm-q[st].t));emit(log1p(d-st));emit((rvb-rva)/denom);}
 if(k!=NF)throw runtime_error("NF");}
}
namespace inherited_V6 { constexpr int F=180;
void feat(std::span<const Q> q,int d,float* out){int j=0;auto add=[&](double v){out[j++]=float(v);};const auto cur=q[d];double den=1.+max(0,cur.a-cur.b);
for(int k=0;k<12;k++){int i=max(0,d-k),p=max(0,i-1);auto a=q[i],b=q[p];add((a.b-b.b)/den);add((a.a-b.a)/den);add(log1p(double(a.t-b.t)));add((a.a-a.b)/den);add((a.b-cur.b)/den);add((a.a-cur.a)/den);}
for(int w:{50,100,250,500,1000,2000}){int l=lower_bound(q.begin(),q.begin()+d+1,cur.t-w,[](Q a,int64_t t){return a.t<t;})-q.begin();int bl=cur.b,bh=cur.b,al=cur.a,ah=cur.a;double bv=0,av=0,upb=0,dna=0,bu=0,ad=0,bu_a=0,ad_b=0;int lastb=l,lasta=l,nb=0,na=0;double bought=0,sold=0;
 for(int i=l;i<=d;i++){auto z=q[i];bl=min(bl,z.b);bh=max(bh,z.b);al=min(al,z.a);ah=max(ah,z.a);if(i==l)continue;int db=z.b-q[i-1].b,da=z.a-q[i-1].a;bv+=abs(db);av+=abs(da);if(db){lastb=i;nb++;}if(da){lasta=i;na++;}if(db>0){upb+=db;bu++;if(da<=0)bu_a++;}if(da<0){dna-=da;ad++;if(db>=0)ad_b++;}bought+=max(0,z.b-cur.a);sold+=max(0,cur.b-z.a);}
 add((cur.a-al)/den);add((ah-cur.a)/den);add((cur.b-bl)/den);add((bh-cur.b)/den);add((cur.b-q[l].b)/den);add((cur.a-q[l].a)/den);add(upb/(1+bv));add(dna/(1+av));add(bu_a/(1+bu));add(ad_b/(1+ad));add(log1p(double(cur.t-q[lastb].t)));add(log1p(double(cur.t-q[lasta].t)));add((nb-na)/double(1+nb+na));add(log1p(double(d-l)));add(bought/(den*(d-l+1)));add(sold/(den*(d-l+1)));add((bh-cur.a)/den);add((cur.b-al)/den);
}if(j!=F)throw runtime_error("count");}
}
