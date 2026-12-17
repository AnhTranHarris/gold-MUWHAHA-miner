#define main entry44_unused_main
#include "../LN44/entry44.cpp"
#undef main
constexpr int G=7,F=24,NEW=G*F+32,BASE=64,ALL=BASE+NEW;
using Features=std::array<float,ALL>;
inline int sg(int v){return (v>0)-(v<0);}
inline float sat45(double v){return float(std::tanh(v));}
Features sequence(const std::vector<Quote>&q,size_t j,int side){
 Features x{};auto b=entry44(q,j,side);std::copy(b.begin(),b.end(),x.begin());auto e=q[j];
 for(int g=0;g<G;g++){
  size_t l=0;if(g<4){size_t n=size_t(8)<<(2*g);l=j>n?j-n:0;}else{I w[]={250,1000,5000};auto it=std::lower_bound(q.begin(),q.begin()+j+1,e.t-w[g-4],[](const Quote&a,I t){return a.t<t;});l=it-q.begin();l=std::max(l,j>4096?j-4096:0);}
  double bsum=0,asum=0,ba=0,aa=0,midabs=0,prevb=0,preva=0,balead=0,ablead=0,bsame=0,asame=0,spabs=0,bu=0,bd=0,au=0,ad=0,both=0,op=0,zero=0,run=0,prun=0,last=0,dt=0,dt2=0; int count=0;double eb=0,ea=0;I tb=q[l].t,ta=tb;
  for(size_t i=l+1;i<=j;i++){double db=side*(q[i].b-q[i-1].b),da=side*(q[i].a-q[i-1].a);double gap=double(q[i].t-q[i-1].t);double w=std::exp(-double(e.t-q[i].t)/std::max(100.,double(e.t-q[l].t)/2));bsum+=db;asum+=da;ba+=std::abs(db);aa+=std::abs(da);midabs+=std::abs(db+da);spabs+=std::abs(da-db);bu+=db>0;bd+=db<0;au+=da>0;ad+=da<0;both+=db!=0&&da!=0;op+=db*da<0;zero+=db==0&&da==0;balead+=prevb*da;ablead+=preva*db;bsame+=prevb*db;asame+=preva*da;prevb=db;preva=da;eb+=w*db;ea+=w*da;if(db!=0)tb=q[i].t;if(da!=0)ta=q[i].t;double s=sg(int(db+da));run=(s==last?run+s:s);prun+=run;last=s;dt+=gap;dt2+=gap*gap;count++;}
  double n=std::max(1,count),d=1+ba+aa;int p=BASE+g*F;
  x[p++]=float(bsum/d);x[p++]=float(asum/d);x[p++]=float((ba-aa)/d);x[p++]=float((bu-bd)/n);x[p++]=float((au-ad)/n);x[p++]=float(both/n);x[p++]=float(op/n);x[p++]=float(zero/n);x[p++]=sat45(20*balead/(1+ba*aa));x[p++]=sat45(20*ablead/(1+ba*aa));x[p++]=sat45(20*bsame/(1+ba*ba));x[p++]=sat45(20*asame/(1+aa*aa));x[p++]=float(spabs/d);x[p++]=float(midabs/d);x[p++]=float(eb/d);x[p++]=float(ea/d);x[p++]=sat45(run/8);x[p++]=sat45(prun/(4*n));x[p++]=sat45(std::log1p(n/(1+dt/1000))/4);x[p++]=sat45(std::sqrt(std::max(0.,dt2/n-dt*dt/n/n))/(1+dt/n));x[p++]=sat45((e.t-tb)/500.);x[p++]=sat45((e.t-ta)/500.);x[p++]=sat45((tb-ta)/250.);x[p++]=sat45(std::log1p(d/n)/4);
 }
 for(int n=0;n<8;n++){int p=BASE+G*F+4*n;if(j<=size_t(n))continue;auto v=q[j-n],u=q[j-n-1];int db=side*(v.b-u.b),da=side*(v.a-u.a);x[p]=sat45(db/25.);x[p+1]=sat45(da/25.);x[p+2]=sat45((v.t-u.t)/250.);x[p+3]=sat45((e.t-v.t)/500.);}
 return x;
}
#ifndef SEQUENCE_NO_MAIN
int main(int argc,char**argv){if(argc!=4)return 2;auto q=read44<Quote>(argv[1]);auto k=read44<Key44>(argv[2]);std::ofstream out(argv[3],std::ios::binary);for(auto a:k){checkkey(q,a);auto x=sequence(q,a.ord-1,a.side);out.write((char*)x.data(),sizeof(x));}return out?0:3;}
#endif
