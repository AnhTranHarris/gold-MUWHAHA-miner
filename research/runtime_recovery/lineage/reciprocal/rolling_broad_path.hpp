#pragma once
// Causal composable path blocks. At most 34x32 increments, keyed by absolute
// identity. Cache only complete received blocks; partial boundaries evaluated
// from the current received span. No window recreation or archive growth.
namespace rolling_broad {
#ifndef TL_BROAD_BLOCK_SIZE
#define TL_BROAD_BLOCK_SIZE 16
#endif
constexpr int BlockSize=TL_BROAD_BLOCK_SIZE,BlockCount=1024/BlockSize+2;
struct Side {
 double lo=0,hi=0,rv=0,pos=0,neg=0,delta=0,weight=0;
 int64_t ilo=0,ihi=0;int up=0,down=0,rise=0,fall=0,first=0,last=0,occ=0;
 static Side one(double p,double end,int64_t i){
  Side x;double dx=end-p;x.lo=min(p,end);x.hi=max(p,end);x.ilo=p<=end?i:i+1;x.ihi=p>=end?i:i+1;
  x.delta=x.weight=dx;x.rv=dx*dx;x.pos=0.+max(dx,0.);x.neg=0.+max(-dx,0.);x.up=dx>0;x.down=dx<0;x.first=x.last=x.up-x.down;return x;
 }
 void append(double end,double dx,int64_t i,int observed,int count){
  if(end<lo){lo=end;ilo=i;}if(end>hi){hi=end;ihi=i;}rv+=dx*dx;pos+=max(dx,0.);neg+=max(-dx,0.);delta+=dx;weight+=count*dx;
  occ+=observed;int sign=(dx>0)-(dx<0);if(sign){up+=sign>0;down+=sign<0;rise+=last<0&&sign>0;fall+=last>0&&sign<0;if(!first)first=sign;last=sign;}
 }
 static Side join(const Side&l,const Side&r,int n){
  Side s=l;if(r.lo<l.lo){s.lo=r.lo;s.ilo=r.ilo;}if(r.hi>l.hi){s.hi=r.hi;s.ihi=r.ihi;}
  s.rv+=r.rv;s.pos+=r.pos;s.neg+=r.neg;s.delta+=r.delta;s.weight+=r.weight+n*r.delta;s.up+=r.up;s.down+=r.down;
  s.rise+=r.rise+(l.last<0&&r.first>0);s.fall+=r.fall+(l.last>0&&r.first<0);
  if(!s.first)s.first=r.first;if(r.last)s.last=r.last;s.occ+=r.occ;return s;
 }
};
struct Path {
 Side b,a;int n=0,first=0,last=0,runs=0;
 double lag=0,spread=0,B=0,A=0,Tm=0,ba=0,bt=0,at=0,up=0,down=0,sc=0,ep=0,em=0,lo=0,hi=0,fb=0,fa=0,lb=0,la=0;
 static Path one(Q x,Q y,int64_t i,Q current){
  Path z;z.n=1;z.b=Side::one(x.b,y.b,i);z.a=Side::one(x.a,y.a,i);
  z.b.occ=y.b>=current.b;z.a.occ=y.a<=current.a;z.B=z.fb=z.lb=double(y.b)-x.b;z.A=z.fa=z.la=double(y.a)-x.a;z.Tm=y.t-x.t;z.spread=y.a-y.b;
  double m=(z.B+z.A)*.5;z.up=max(0.,m);z.down=max(0.,-m);z.sc=abs(z.A-z.B);z.ep=z.B>0&&z.A<=0;z.em=z.A<0&&z.B>=0;
  z.lo=min(mid(x),mid(y));z.hi=max(mid(x),mid(y));z.first=z.last=(m>0)-(m<0);return z;
 }
 void append(Q x,Q y,int64_t i,Q cur){
  if(!n){*this=one(x,y,i,cur);return;}
  double db=double(y.b)-x.b,da=double(y.a)-x.a,dt=y.t-x.t,m=(db+da)*.5;
  ++n;b.append(y.b,db,i+1,y.b>=cur.b,n);a.append(y.a,da,i+1,y.a<=cur.a,n);
  lag+=lb*da-la*db;spread+=y.a-y.b;ba+=B*da-A*db;bt+=B*dt-Tm*db;at+=A*dt-Tm*da;
  B+=db;A+=da;Tm+=dt;up+=max(0.,m);down+=max(0.,-m);sc+=abs(da-db);ep+=db>0&&da<=0;em+=da<0&&db>=0;
  lo=min(lo,mid(y));hi=max(hi,mid(y));int sign=(m>0)-(m<0);if(sign){runs+=last&&last!=sign;if(!first)first=sign;last=sign;}
  lb=db;la=da;
 }
 static Path join(const Path&l,const Path&r){
  if(!l.n)return r;if(!r.n)return l;
  Path z=l;z.b=Side::join(l.b,r.b,l.n);z.a=Side::join(l.a,r.a,l.n);z.n+=r.n;
  z.lag+=r.lag+l.lb*r.fa-l.la*r.fb;z.spread+=r.spread;
  z.ba+=r.ba+l.B*r.A-l.A*r.B;z.bt+=r.bt+l.B*r.Tm-l.Tm*r.B;z.at+=r.at+l.A*r.Tm-l.Tm*r.A;
  z.B+=r.B;z.A+=r.A;z.Tm+=r.Tm;z.up+=r.up;z.down+=r.down;z.sc+=r.sc;z.ep+=r.ep;z.em+=r.em;
  z.lo=min(l.lo,r.lo);z.hi=max(l.hi,r.hi);z.runs+=r.runs+(l.last&&r.first&&l.last!=r.first);if(!z.first)z.first=r.first;if(r.last)z.last=r.last;z.lb=r.lb;z.la=r.la;
  return z;
 }
};
struct Block{int64_t start=-1;Path path;array<int32_t,BlockSize>b{},a{};};
struct TransitionOwner {
 struct Window{int64_t left=1,right=0;array<int,25> count{};}w[2];
 uint64_t updates=0;
 static int state(const Q*q,int64_t i){int64_t b=int64_t(q[i].b)-q[i-1].b,a=int64_t(q[i].a)-q[i-1].a,m=b+a,sp=a-b;return m==0?4:(m>0?0:2)+(sp>0);}
 void features(const Q*q,int64_t base,int64_t i,float*out){
  for(int k=0;k<2;k++){
   auto&z=w[k];int64_t left=max(base+1,i-(k?256:64)+1);
   // transitions have end ordinals in (left,i]. Sparse or disjoint queries
   // initialize only the requested suffix. Otherwise enter/expire each delta.
   if(left>z.right||left<z.left||i<z.right){z.count.fill(0);z.left=left;z.right=left;}
   while(z.left<left){++z.left;--z.count[5*state(q,z.left-1)+state(q,z.left)];++updates;}
   while(z.right<i){++z.right;++z.count[5*state(q,z.right-1)+state(q,z.right)];++updates;}
   int denom=max<int64_t>(1,i-left);for(int j=0;j<25;j++)*out++=float(z.count[j])/denom;
  }
 }
};
struct Owner{TransitionOwner transition;
 array<Block,BlockCount> blocks{};uint64_t raw=0,builds=0,hits=0,queries=0;
 Path segment(const Q*data,int64_t l,int64_t end,Q cur){
  Path z;
  while(l<end){
   if(l%BlockSize==0&&end-l>=BlockSize){
    auto &v=blocks[(l/BlockSize)%BlockCount];
    if(v.start!=l){
     v.start=l;v.path=Path{};++builds;
     for(int i=0;i<BlockSize;i++){Q y=data[l+i+1];v.path.append(data[l+i],y,l+i,cur);v.b[i]=y.b;v.a[i]=y.a;++raw;}
     sort(v.b.begin(),v.b.end());sort(v.a.begin(),v.a.end());
    }else ++hits;
    Path p=v.path;p.b.occ=v.b.end()-lower_bound(v.b.begin(),v.b.end(),cur.b);p.a.occ=upper_bound(v.a.begin(),v.a.end(),cur.a)-v.a.begin();z=Path::join(z,p);l+=BlockSize;
   }else{z.append(data[l],data[l+1],l,cur);++l;++raw;}
  }
  return z;
 }
 static void emit89(const Path&z,Q current,Q start,int64_t i,int64_t l,float*&v8,float*&v9){
  double s=current.a-current.b,span=max<int64_t>(1,i-l);
  for(int side=0;side<2;side++){const auto&w=side?z.a:z.b;double p=side?-current.a:current.b,lo=side?-w.hi:w.lo,hi=side?-w.lo:w.hi;
   double de=1+sqrt(w.rv)+s;double st=side?-start.a:start.b;int64_t il=side?w.ihi:w.ilo,ih=side?w.ilo:w.ihi;
   *v8++=(p-lo)/de;*v8++=(hi-p)/de;*v8++=(p-st)/de;*v8++=(side?w.neg-w.pos:w.pos-w.neg)/(1+w.pos+w.neg);
   *v8++=(side?-w.weight:w.weight)/span/de;*v8++=double(i-il)/span;*v8++=double(ih-il)/span;*v8++=(side?w.fall:w.rise)/(1.+w.up+w.down);*v8++=log1p(double(current.t-start.t))/10.;
  }
  for(int side=0;side<2;side++){const auto&w=side?z.b:z.a;double p=side?-current.b:current.a,lo=side?-w.hi:w.lo,hi=side?-w.lo:w.hi;
   double de=1+sqrt(w.rv)+s;double st=side?-start.b:start.a;int64_t il=side?w.ihi:w.ilo;
   *v9++=(p-lo)/de;*v9++=(hi-p)/de;*v9++=(p-st)/de;*v9++=double(i-il)/span;*v9++=w.occ/span;*v9++=(side?-z.lag:z.lag)/(de*de);*v9++=(z.spread/span-s)/de;*v9++=(w.rise+w.fall)/span;
  }
 }
 static void emit10(const Path&p,Q cur,Q old,int64_t i,int64_t l,float*&o){
  double span=max(1.,double(cur.t-old.t)),z=1+sqrt(p.b.rv+p.a.rv)+cur.a-cur.b,k=max<int64_t>(1,i-l);
  *o++=p.B/z;*o++=p.A/z;*o++=p.ba/(z*z);*o++=p.bt/span/z;*o++=p.at/span/z;*o++=log1p(span)/12;
  *o++=(p.up-p.down)/(1+p.up+p.down);*o++=p.sc/z;*o++=p.ep/k;*o++=p.em/k;*o++=-(p.lo-mid(cur))/z;*o++=(p.hi-mid(cur))/z;*o++=p.runs/k;*o++=(p.b.rv-p.a.rv)/(1+p.b.rv+p.a.rv);*o++=log1p(p.up+p.down)/8;
 }
 void features(const Q*data,int64_t base,int64_t i,float*v8,float*v9,float*v10,float*v11trans){
  ++queries;transition.features(data,base,i,v11trans);Q cur=data[i];Path p;int64_t end=i;
  for(int n:{8,16,32,64,128,256,512,1024}){
   auto l=max(base,i-n);p=Path::join(segment(data,l,end,cur),p);end=l;
   if(!p.n){p.b.lo=p.b.hi=cur.b;p.a.lo=p.a.hi=cur.a;p.b.ilo=p.b.ihi=p.a.ilo=p.a.ihi=i;p.lo=p.hi=mid(cur);}
   if(n==8||n==32||n==128||n==512)emit89(p,cur,data[l],i,l,v8,v9);else emit10(p,cur,data[l],i,l,v10);

  }
 }
};
}
