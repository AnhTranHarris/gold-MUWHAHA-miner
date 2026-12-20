#pragma once
namespace hftgeom {
constexpr int W[10]={50,100,250,500,750,1000,2000,3000,5000,8000},T[4]={2,5,13,32};
static inline double mid(const Q*q,int j){return .5*(q[j].a+q[j].b);}
static inline int cash(const Q*q,int f,int j,int s){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;}
static int lower(const Q*q,int l,int n,int64_t t){return int(std::lower_bound(q+l,q+n,t,[](const Q&x,int64_t t){return x.t<t;})-q);}
struct Swing{double ext=0,turn=0,len=0;int64_t et=0,tt=0,dt=0;int dir=0,n=0;void step(double p,int64_t t,double th){if(!dir){if(std::abs(p-ext)>=th){dir=p>ext?1:-1;turn=ext;tt=et;ext=p;et=t;}return;}if(dir*(p-ext)>0){ext=p;et=t;}else if(dir*(ext-p)>=th){len=std::abs(ext-turn);dt=et-tt;turn=ext;tt=et;ext=p;et=t;dir=-dir;n++;}}};

struct Path {
 const Q*q=nullptr;int a=0,sg=1,side=0,st=0,last=0;
 std::vector<double> tr,var,pos,neg,tw;std::array<Swing,3> sw;
 int firsthit[4]{-1,-1,-1,-1};int hi=0,lo=0,peaks=0,troughs=0,run=0,ds0=0;int64_t ht=0,lt=0;double ema[3]{},vel=0,slow=0;int ptr[10]{};double scale=10,pre=0,origin=0;
 void init(const Q*data,int fill,int s){
  q=data;a=st=fill;side=s;sg=s?-1:1;
  while(st>0&&q[st].t-q[st-1].t<=2000&&(q[st-1].t>=q[a].t-8000||a-st<64))--st;
  tr.assign(1,0);var.assign(1,0);pos.assign(1,0);neg.assign(1,0);tw.assign(1,0);sw={};
  for(auto&w:sw){w.ext=w.turn=mid(q,st);w.et=w.tt=q[st].t;}
  hi=lo=cash(q,a,a,side);for(int i=0;i<4;i++)firsthit[i]=hi>=std::array<int,4>{100,200,300,500}[i]?a:-1;peaks=troughs=run=ds0=0;ht=lt=q[a].t;for(double&v:ema)v=mid(q,st);vel=slow=0;std::fill(ptr,ptr+10,st);scale=10;pre=0;origin=mid(q,a);last=st;
  float dummy[96];for(int j=st+1;j<=a;++j)step(j,dummy);
 }
 void step(int j,float*x){
  if(j!=last+1)throw std::runtime_error("HFT path clock");last=j;tr.push_back(0);var.push_back(0);pos.push_back(0);neg.push_back(0);tw.push_back(0);
 int k=j-st;double p=mid(q,j),p0=mid(q,j-1),d=p-p0,dt=q[j].t-q[j-1].t;tr[k]=tr[k-1]+std::abs(d);var[k]=var[k-1]+d*d;pos[k]=pos[k-1]+(d>0);neg[k]=neg[k-1]+(d<0);tw[k]=tw[k-1]+p0*dt;
 for(int w=0;w<3;w++){ema[w]+=(p-ema[w])*(-std::expm1(-dt/std::array<double,3>{100,500,2000}[w]));sw[w].step(p,q[j].t,std::array<double,3>{5,15,45}[w]);}
 vel+=(sg*d-vel)*.5;slow+=(sg*d-slow)*.1;int ds=(d*sg>0)-(d*sg<0);if(ds){run=ds==ds0?run+ds:ds;ds0=ds;}
 if(j==a){scale=std::max(10.,std::sqrt(var[k]/std::max(1.,(q[a].t-q[st].t)/1000.)));pre=sg*(origin-mid(q,st));}
 for(int w=0;w<10;w++)while(ptr[w]<j&&q[ptr[w]+1].t<=q[j].t-W[w])++ptr[w];
 if(j<=a)return;
 int cv=cash(q,a,j,side);for(int k=0;k<4;k++)if(firsthit[k]<0&&cv>=std::array<int,4>{100,200,300,500}[k])firsthit[k]=j;if(cv>hi){hi=cv;ht=q[j].t;peaks++;}if(cv<lo){lo=cv;lt=q[j].t;troughs++;}double age=q[j].t-q[a].t;
 x[0]=cv/100.;x[1]=hi/100.;x[2]=lo/100.;x[3]=(hi-cv)/100.;x[4]=(cv-lo)/100.;x[5]=age/30000.;x[6]=(q[j].a-q[j].b)/100.;x[7]=(q[a].a-q[a].b)/100.;x[8]=(q[j].t-ht)/1000.;x[9]=(q[j].t-lt)/1000.;x[10]=scale/100.;x[11]=pre/100.;x[12]=sg*(p-origin)/std::max(1.,tr[k]-tr[a-st]);x[13]=peaks/10.;x[14]=troughs/10.;x[15]=dt/1000.;
 for(int w=0;w<14;w++){int l=w<10?ptr[w]:std::max(st,j-T[w-10]);int u=l-st;double travel=tr[k]-tr[u],disp=sg*(p-mid(q,l)),dur=q[j].t-q[l].t;int b=16+4*w;x[b]=disp/scale;x[b+1]=disp/std::max(1.,travel);x[b+2]=sg*((pos[k]-pos[u])-(neg[k]-neg[u]))/std::max(1,j-l);x[b+3]=w<10?std::min(4.,double(j-l)*100./W[w]):std::min(4.,dur/(100.*T[w-10]));}
 x[72]=vel/scale;x[73]=slow/scale;x[74]=(vel-slow)/scale;x[75]=run/8.;for(int w=0;w<3;w++)x[76+w]=sg*(p-ema[w])/scale;
 int l=ptr[5];double td=q[j].t-q[l].t;x[79]=td>0?sg*(p-(tw[k]-tw[l-st])/td)/scale:0;
 for(int w=0;w<3;w++){auto&v=sw[w];int b=80+5*w;x[b]=v.n>0;x[b+1]=v.dir*sg;x[b+2]=v.n?sg*(p-v.turn)/std::max(1.,v.len):0;x[b+3]=v.n?std::min(5.,double(q[j].t-v.tt)/std::max<int64_t>(1,v.dt)):0;x[b+4]=v.n?std::abs(v.ext-p)/std::max(1.,v.len):0;}
 x[95]=std::sin(6.28318530718*(q[j].t%86400000)/86400000.);

 }
};
}
