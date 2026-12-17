#include <zlib.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cmath>
struct Q{int64_t t;int32_t b,a;}; static_assert(sizeof(Q)==16);
int main(int argc,char**argv){if(argc!=3)return 2;gzFile g=gzopen(argv[1],"rb");if(!g)return 3;gzbuffer(g,1<<20);FILE*out=fopen(argv[2],"wb");if(!out)return 4;char l[4096];Q prev{};long long rows=0,n=0,back=0,invalid=0;while(gzgets(g,l,sizeof l)){if(l[0]!='R'||strncmp(l,"REAL,",5))continue;char*p=l+5;Q q{};q.t=strtoll(p,&p,10);p=strchr(p+1,',');if(!p)return 5;q.b=std::lround(strtod(p+1,&p)*100);q.a=std::lround(strtod(p+1,&p)*100);rows++;if(q.b<=0||q.a<q.b){invalid++;continue;}if(q.t<prev.t)back++;if(q.t==prev.t&&q.a==prev.a&&q.b==prev.b)continue;fwrite(&q,sizeof q,1,out);prev=q;n++;}fprintf(stderr,"rows=%lld unique=%lld backward=%lld invalid=%lld last=%lld\n",rows,n,back,invalid,(long long)prev.t);fclose(out);return gzclose(g)!=Z_OK;}
