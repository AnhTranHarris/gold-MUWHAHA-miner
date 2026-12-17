#include "../LN_FULL_RECONSTRUCTION/observer.hpp"
#include <iostream>
#include <cstring>
struct Row{I t,fill;int32_t mask;float x[80];} __attribute__((packed));
struct Out{I t,fill;int32_t mask;float p[5];} __attribute__((packed));
static_assert(sizeof(Row)==340);static_assert(sizeof(Out)==40);
int main(int argc,char**argv){try{if(argc!=6)return 2;Forest d,a,s,r;d.read(argv[2]);a.read(argv[3]);s.read(argv[4]);r.read(argv[5]);if(d.cls!=3||a.cls!=1||s.cls!=1||r.cls!=1)return 3;FILE*f=fopen(argv[1],"rb");if(!f)return 4;setvbuf(f,nullptr,_IOFBF,1<<20);setvbuf(stdout,nullptr,_IOFBF,1<<20);std::vector<Row> buf(2048);std::vector<Out> out(2048);I total=0;size_t n;while((n=fread(buf.data(),sizeof(Row),buf.size(),f))){for(size_t i=0;i<n;i++){Row &z=buf[i];Out&o=out[i];o.t=z.t;o.fill=z.fill;o.mask=z.mask;float x[80];std::memcpy(x,z.x,sizeof x);double p[3],t[1],u[1],v[1];d.score(x,p);a.score(x,t);s.score(x,u);r.score(x,v);double h=1/(1+exp(-t[0])),b=1/(1+exp(-u[0]));o.p[0]=p[1];o.p[1]=p[2];o.p[2]=h*b;o.p[3]=h*(1-b);o.p[4]=1/(1+exp(-v[0]));}if(fwrite(out.data(),sizeof(Out),n,stdout)!=n)return 5;total+=n;}if(ferror(f)||fclose(f)||ferror(stdout))return 6;fprintf(stderr,"scores=%lld\n",(long long)total);return 0;}catch(const std::exception&e){fprintf(stderr,"%s\n",e.what());return 7;}}
