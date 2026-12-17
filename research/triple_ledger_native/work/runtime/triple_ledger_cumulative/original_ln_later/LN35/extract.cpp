#include <zlib.h>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <cmath>
struct Q{int64_t t;int32_t b,a;};static_assert(sizeof(Q)==16);
int main(int argc,char**argv){if(argc!=3)return 2;gzFile f=gzopen(argv[1],"rb");if(!f)return 3;gzbuffer(f,1<<20);FILE*out=fopen(argv[2],"wb");if(!out)return 4;setvbuf(out,nullptr,_IOFBF,1<<20);char s[2048];const char*h="run_label,time_msc,time,bid,ask,";if(!gzgets(f,s,sizeof(s))||strncmp(s,h,strlen(h)))return 5;int64_t n=0,last=-1,first=-1;while(gzgets(f,s,sizeof(s))){if(strncmp(s,"REAL,",5))return 6;char *p=s+5,*e;int64_t t=strtoll(p,&e,10);if(*e!=','||t<last)return 7;p=strchr(e+1,',');if(!p)return 8;double b=strtod(p+1,&e);if(*e!=',')return 9;double a=strtod(e+1,&e);if(*e!=','||!std::isfinite(a)||!std::isfinite(b)||a<b||b<=0)return 10;Q q{t,int32_t(llround(b*100)),int32_t(llround(a*100))};if(fwrite(&q,16,1,out)!=1)return 11;if(n++==0)first=t;last=t;}if(gzclose(f)!=Z_OK||fclose(out))return 12;fprintf(stderr,"rows=%lld first=%lld last=%lld\n",(long long)n,(long long)first,(long long)last);}
