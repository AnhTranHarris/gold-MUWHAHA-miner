#pragma once
// Single received suffix traversal. Separate V8 trajectory, V9 executable
// price/occupancy, V10 bid/ask/time-area features retain their original order.
// Composition prepends one increment to the suffix, using Chen's area identity.
// Integer quote increments and milliseconds are represented exactly in doubles
// at the supported price/time ranges. Normalize weighted area only on emission.
namespace cooperative_path {
struct Side{
 double lo,hi,rv=0,pos=0,neg=0,delta=0,weight=0,next=0;
 int ilo,ihi,up=0,down=0,rise=0,fall=0,first=0,occ=0;
 Side(double p,int j):lo(p),hi(p),ilo(j),ihi(j){}
 void prepend(double p,double dx,int j,bool observed){
  if(p<=lo){lo=p;ilo=j;}if(p>=hi){hi=p;ihi=j;}
  rv+=dx*dx;pos+=max(dx,0.);neg+=max(-dx,0.);delta+=dx;weight+=delta;occ+=observed;
  int sign=(dx>0)-(dx<0);if(sign){up+=sign>0;down+=sign<0;rise+=sign<0&&first>0;fall+=sign>0&&first<0;first=sign;}
  next=dx;
 }
};
inline void features(std::span<const Q> q,int d,float*v8,float*v9,float*v10){
 Side b(q[d].b,d),a(q[d].a,d);
 double lag=0,spread=0,B=0,A=0,Tm=0,ba=0,bt=0,at=0,up=0,down=0,sc=0,ep=0,em=0,lo=0,hi=0;
 int runs=0,first=0,prevN=0;double s=q[d].a-q[d].b;
 auto emit89=[&](int l){
  double span=max(1,d-l);
  // V8: bid, then negative ask. The earliest extrema tie is preserved.
  for(int side=0;side<2;side++){const auto&z=side?a:b;double p=side?-q[d].a:q[d].b,lo=side?-z.hi:z.lo,hi=side?-z.lo:z.hi;
   double de=1+sqrt(z.rv)+s;double start=side?-q[l].a:q[l].b;int il=side?z.ihi:z.ilo,ih=side?z.ilo:z.ihi;
   *v8++=(p-lo)/de;*v8++=(hi-p)/de;*v8++=(p-start)/de;*v8++=(side?z.neg-z.pos:z.pos-z.neg)/(1+z.pos+z.neg);
   *v8++=(side?-z.weight:z.weight)/span/de;*v8++=double(d-il)/span;*v8++=double(ih-il)/span;
   *v8++=(side?z.fall:z.rise)/(1.+z.up+z.down);*v8++=log1p(double(q[d].t-q[l].t))/10.;
  }
  // V9: ask, then negative bid, including the original asymmetric occupancy.
  for(int side=0;side<2;side++){const auto&z=side?b:a;double p=side?-q[d].b:q[d].a,lo=side?-z.hi:z.lo,hi=side?-z.lo:z.hi;
   double de=1+sqrt(z.rv)+s;double start=side?-q[l].b:q[l].a;int il=side?z.ihi:z.ilo;
   *v9++=(p-lo)/de;*v9++=(hi-p)/de;*v9++=(p-start)/de;*v9++=double(d-il)/span;*v9++=z.occ/span;
   *v9++=(side?-lag:lag)/(de*de);*v9++=(spread/span-s)/de;*v9++=(z.rise+z.fall)/span;
  }
 };
 auto emit10=[&](int l){
  double span=max(1.,double(q[d].t-q[l].t)),z=1+sqrt(b.rv+a.rv)+s,k=max(1,d-l),m=(B+A)*.5;
  *v10++=B/z;*v10++=A/z;*v10++=ba/(z*z);*v10++=bt/span/z;*v10++=at/span/z;*v10++=log1p(span)/12;
  *v10++=(up-down)/(1+up+down);*v10++=sc/z;*v10++=ep/k;*v10++=em/k;*v10++=-lo/z;*v10++=hi/z;*v10++=runs/k;*v10++=(b.rv-a.rv)/(1+b.rv+a.rv);*v10++=log1p(up+down)/8;
 };
 int limits89[]={8,32,128,512},limits10[]={16,64,256,1024};int h=0,g=0;
 for(int n=0;n<=min(d,1024);n++){
  int l=d-n;
  if(n){
   const auto&x=q[l];const auto&y=q[l+1];double db=double(y.b)-x.b,da=double(y.a)-x.a,dt=y.t-x.t;
   if(prevN)lag+=a.next*db-b.next*da;prevN++;
   b.prepend(x.b,db,l,y.b>=q[d].b);a.prepend(x.a,da,l,y.a<=q[d].a);spread+=y.a-y.b;
   ba+=db*A-da*B;bt+=db*Tm-dt*B;at+=da*Tm-dt*A;B+=db;A+=da;Tm+=dt;
   double m=(db+da)*.5;up+=max(0.,m);down+=max(0.,-m);sc+=abs(da-db);ep+=db>0&&da<=0;em+=da<0&&db>=0;
   double p=-(B+A)*.5;lo=min(lo,p);hi=max(hi,p);int sign=(m>0)-(m<0);if(sign){runs+=first&&sign!=first;first=sign;}
  }
  while(h<4&&n==min(d,limits89[h])){emit89(l);++h;}
  while(g<4&&n==min(d,limits10[g])){emit10(l);++g;}
 }
}
}
