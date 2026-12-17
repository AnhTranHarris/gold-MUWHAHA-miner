#include <algorithm>
#include <cmath>
#include <cstdint>
struct Q{int64_t t;int32_t b,a;};
constexpr int G=24;
struct Swing{double origin=0,ex=0,down=0,up=0,thr=0;int dir=0;void push(double v){if(dir==0){if(v>=origin+thr){dir=1;ex=v;}else if(v<=origin-thr){dir=-1;ex=v;}return;}if(dir>0){if(v>ex)ex=v;else if(ex-v>=thr){up=ex-origin;origin=ex;ex=v;dir=-1;}}else{if(v<ex)ex=v;else if(v-ex>=thr){down=origin-ex;origin=ex;ex=v;dir=1;}}}};
extern "C" void geom(const Q*q,int n,const int*f,const int8_t*s,int N,const int*off,const int*j,float*out){
 const double ratios[]={.382,.618,1.,1.618};
 for(int i=0;i<N;i++){int st=f[i],l=st;double side=s[i]?-1.:1.;auto mid=[&](int k){return side*(q[k].a+q[k].b)*.005;};double v0=mid(st),lo=v0,hi=v0;while(l>0&&q[l-1].t>=q[st].t-5000&&q[l].t-q[l-1].t<=2000){--l;lo=std::min(lo,mid(l));hi=std::max(hi,mid(l));}double scale=std::max({.05,(hi-lo)*.5,(q[st].a-q[st].b)*.01});Swing a[4];for(int k=0;k<4;k++){a[k].origin=a[k].ex=mid(l);a[k].thr=scale*ratios[k];}int p=l;for(int h=off[i];h<off[i+1];h++){int o=j[h];while(p<=o){double v=mid(p++);for(auto &z:a)z.push(v);}double v=mid(o);for(int k=0;k<4;k++){auto&z=a[k];float*x=out+int64_t(h)*G+6*k;double leg=z.dir*(z.ex-z.origin);double retr=z.dir*(z.ex-v);x[0]=z.dir;x[1]=leg;x[2]=z.down;x[3]=z.up;x[4]=retr/std::max(z.thr,leg);x[5]=z.dir<0&&z.down>0?std::max(0.,1.618*z.down-(z.origin-v)):0.;}}}
}
