#include <zlib.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <array>
struct Q{int64_t t;int32_t b,a;};static_assert(sizeof(Q)==16);
int cents(const char*p){int n=0;while(*p>='0'&&*p<='9')n=n*10+*p++-'0';n*=100;if(*p=='.'){++p;if(*p>='0'&&*p<='9')n+=10*(*p++-'0');if(*p>='0'&&*p<='9')n+=*p-'0';}return n;}
int main(int argc,char**argv){if(argc!=3)return 1;gzFile in=gzopen(argv[1],"rb");if(!in)return 2;gzbuffer(in,1<<20);char row[4096];std::array<FILE*,13> out{};int64_t count[13]={},first=0,last=0;while(gzgets(in,row,sizeof row)){if(strncmp(row,"REAL,",5)!=0)continue;char* p=row+5;int64_t t=strtoll(p,&p,10);if(*p!=',')return 3;++p;int m=atoi(p+5);p=strchr(p,',')+1;int b=cents(p);p=strchr(p,',')+1;int a=cents(p);if(m<1||m>12||b<=0||a<b||t<last)return 4;if(!first)first=t;last=t;if(!out[m]){char file[1024];snprintf(file,sizeof file,"%s/month%02d.bin",argv[2],m);out[m]=fopen(file,"ab");if(!out[m])return 5;setvbuf(out[m],nullptr,_IOFBF,1<<20);}Q q{t,b,a};if(fwrite(&q,sizeof q,1,out[m])!=1)return 6;count[m]++;}int err;gzerror(in,&err);if(err!=Z_OK&&err!=Z_STREAM_END)return 7;gzclose(in);for(int m=1;m<=12;m++)if(out[m]){fclose(out[m]);printf("month %02d %lld\n",m,(long long)count[m]);}printf("first %lld last %lld\n",(long long)first,(long long)last);}
