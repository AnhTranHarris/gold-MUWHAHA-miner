#include <zlib.h>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <array>
#include <cstdint>
int main(int argc,char**argv){gzFile f=gzopen(argv[1],"rb");if(!f)return 1;gzbuffer(f,1<<20);char line[4096];if(!gzgets(f,line,sizeof line))return 2;uint64_t n=0,bad=0,last=0,vol=0,real=0;std::array<uint64_t,8>flag{};while(gzgets(f,line,sizeof line)){char*p=line,*c[9];c[0]=p;bool ok=true;for(int i=1;i<9;i++){p=strchr(p,',');if(!p){ok=false;break;}c[i]=++p;}if(!ok){bad++;continue;}auto nz=[&](int i){for(char*q=c[i];q<c[i+1]-1;q++)if(*q>='1'&&*q<='9')return true;return false;};n++;last+=nz(5);vol+=nz(6);real+=nz(7);int v=atoi(c[8]);for(int k=0;k<8;k++)flag[k]+=(v>>k)&1;}int err=0;gzerror(f,&err);gzclose(f);if(err!=Z_OK&&err!=Z_STREAM_END)return 3;printf("%s,%llu,%llu,%llu,%llu,%llu",argv[1],(unsigned long long)n,(unsigned long long)bad,(unsigned long long)last,(unsigned long long)vol,(unsigned long long)real);for(auto v:flag)printf(",%llu",(unsigned long long)v);puts("");}
