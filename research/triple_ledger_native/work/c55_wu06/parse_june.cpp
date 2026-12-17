#include <zlib.h>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
struct Q{int64_t t;int32_t b,a;};
int main(int argc,char**argv){FILE* o[4]; long n[4]={};for(int i=0;i<4;i++){char p[1000];sprintf(p,"%s/month%02d.bin",argv[1],i+6);o[i]=fopen(p,"wb");}char buf[8192];Q prev={-1,0,0};for(int k=2;k<argc;k++){gzFile g=gzopen(argv[k],"rb");if(!g)return 2;while(gzgets(g,buf,sizeof(buf))){char* p=strchr(buf,',');if(!p)continue;char* e;int64_t t=strtoll(p+1,&e,10);if(t<1780272000000LL)continue; if(t>=1782864000000LL)goto done;int m=0; p=strchr(e+1,',');if(!p)return 3;int b=(int)(strtod(p+1,&e)*100+0.5);int a=(int)(strtod(e+1,&e)*100+0.5);Q q={t,b,a};if(q.t==prev.t&&q.b==prev.b&&q.a==prev.a)continue;if(t<prev.t)return 4;prev=q;fwrite(&q,sizeof(q),1,o[m]);n[m]++;}gzclose(g);}done:for(int i=0;i<4;i++){fclose(o[i]);printf("%d %ld\n",i+1,n[i]);} }
