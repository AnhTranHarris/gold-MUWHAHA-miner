#pragma once
// Source-only state bank. No historical targets, trade-state labels, or fixed minute admissions.
struct SB {
 I h,key=-1; double o=0,hi=0,lo=0,c=0,po=0,ph=0,pl=0,pc=0,atr=1,ef=0,es=0,efd=0,esd=0,sig=0; bool ready=false;
 explicit SB(I k):h(k){}; void reset(){key=-1;ready=false;atr=1;}
 void update(I t,double p){I k=t/h;if(key<0){key=k;o=hi=lo=c=po=ph=pl=pc=ef=es=efd=esd=p;sig=0;return;}if(k!=key){double tr=std::max({hi-lo,std::abs(hi-pc),std::abs(lo-pc)});atr=ready?.94*atr+.06*tr:std::max(1.,tr);ef+=.35*(c-ef);es+=.12*(c-es);efd+=.35*(ef-efd);esd+=.12*(es-esd);double mac=(2*ef-efd)-(2*es-esd);sig+=.2*(mac-sig);po=o;ph=hi;pl=lo;pc=c;ready=true;key=k;o=hi=lo=p;}hi=std::max(hi,p);lo=std::min(lo,p);c=p;}
 void feat(double p,float*&x)const{double den=std::max(1.,atr),mac=(2*ef-efd)-(2*es-esd);*x++=(p-o)/den;*x++=(p-ph)/den;*x++=(p-pl)/den;*x++=(2*p-hi-lo)/(1+hi-lo);*x++=(pc-po)/den;*x++=std::log1p(hi-lo);*x++=(p-(2*ef-efd))/den;*x++=(mac-sig)/den;}
};
struct Mark{std::array<double,7> a{};};
struct DC{double extreme=0,anchor=0;int dir=0;I turn=0;void init(I t,double p){extreme=anchor=p;dir=0;turn=t;}void update(I t,double p,double th){if(dir==0){if(std::abs(p-anchor)>=th){dir=p>anchor?1:-1;extreme=p;turn=t;}}else if(dir>0){if(p>extreme)extreme=p;else if(extreme-p>=th){anchor=extreme;extreme=p;dir=-1;turn=t;}}else{if(p<extreme)extreme=p;else if(p-extreme>=th){anchor=extreme;extreme=p;dir=1;turn=t;}}}void feat(I t,double p,double den,float*&x)const{*x++=dir;*x++=(p-anchor)/den;*x++=(p-extreme)/den;*x++=std::log1p(double(t-turn));}};
struct StructBank {
 std::array<SB,8> bar{SB(250),SB(500),SB(1000),SB(5000),SB(15000),SB(30000),SB(60000),SB(300000)};
 std::array<I,5> tau{250,1000,5000,15000,60000};std::array<Mark,5> mark{};std::array<std::array<float,4097>,5> dec{};std::array<DC,3> dc{};
 double v=0;I last=-1;double p=0,sp=0;int b=0,a=0;StructBank(){for(int k=0;k<5;k++)for(int j=0;j<=4096;j++)dec[k][j]=std::exp(-double(j)/tau[k]);}
 void update(const Q&q){double m=(double(q.b)+q.a)*.5,s=q.a-q.b;bool reset=last<0||q.t-last>300000;I dt=reset?0:q.t-last;double d=reset?0:m-p,db=reset?0:q.b-b,da=reset?0:q.a-a,ds=reset?0:s-sp;if(reset){for(auto&z:bar)z.reset();mark={};for(auto&z:dc)z.init(q.t,m);v=0;}
  for(auto&z:bar)z.update(q.t,m);
  std::array<double,7> z{double(db>0),double(db<0),double(da>0),double(da<0),double(ds>0),double(ds<0),1.};for(int k=0;k<5;k++){double g=dt<=4096?dec[k][dt]:std::exp(-double(dt)/tau[k]);for(int j=0;j<7;j++)mark[k].a[j]=g*mark[k].a[j]+z[j];}
  double g=dt<=4096?dec[2][dt]:std::exp(-double(dt)/tau[2]);v=g*v+d*d;double den=std::sqrt(1+v);for(int k=0;k<3;k++)dc[k].update(q.t,m,std::max({2.,s*.35,den*(.35+.45*k)}));last=q.t;p=m;sp=s;b=q.b;a=q.a;
 }
 void feat(float*x)const{float*z=x;for(auto&b:bar)b.feat(p,z);for(auto&m:mark){auto&a=m.a;*z++=std::log1p(a[6]);*z++=(a[0]-a[1])/(1+a[0]+a[1]);*z++=(a[2]-a[3])/(1+a[2]+a[3]);*z++=(a[4]-a[5])/(1+a[4]+a[5]);*z++=(a[0]+a[2]-a[1]-a[3])/(1+a[0]+a[1]+a[2]+a[3]);}double den=std::sqrt(1+v);for(auto&d:dc)d.feat(last,p,den,z);if(z-x!=101)throw std::runtime_error("structural width");}
};
