#include "broad_frame.hpp"
int main(int argc,char**argv){
 if(argc!=5)return 1;
 Tape t(argv[1]);size_t offset=stoull(argv[2]),n=stoull(argv[3]);
 if(offset+n>t.n)return 2;
 Market m;R123Geometry r;ofstream f(argv[4],ios::binary);
 for(size_t d=0;d<n;d++){
  const Q q=t.q[offset+d];m.advance(q);r.advance(q);
  if(m.events||r.mask){int64_t row[]={int64_t(d),q.t,m.events,r.mask};f.write((const char*)row,sizeof row);}
 }
 return f?0:3;
}
