#include <zlib.h>
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
struct Q{int64_t t;int32_t b,a;};
static_assert(sizeof(Q)==16);
int price(const char*&p){int v=0;while(*p>='0'&&*p<='9')v=v*10+*p++-'0';v*=100;if(*p=='.'){++p;if(*p>='0'&&*p<='9')v+=10*(*p++-'0');if(*p>='0'&&*p<='9')v+=*p++-'0';if(*p>='5'&&*p<='9')v++;}while(*p!=',')++p;++p;return v;}
int main(int argc,char**argv){if(argc!=3)return 1;gzFile g=gzopen(argv[1],"rb");if(!g)return 2;gzbuffer(g,1<<20);FILE* out[13]{};std::vector<char>b((1<<22)+4096);size_t rem=0;long long count=0;while(1){int n=gzread(g,b.data()+rem,1<<22);if(n<0)return 3;if(!n)break;char* p=b.data();char* end=p+rem+n;while(p<end){char* e=(char*)memchr(p,'\n',end-p);if(!e)break;if(!memcmp(p,"REAL,",5)){const char*s=p+5;int64_t t=0;while(*s>='0'&&*s<='9')t=t*10+*s++-'0';++s;int m=(s[5]-'0')*10+s[6]-'0';if(m<1||m>12)return 5;s=strchr(s,',')+1;int bid=price(s),ask=price(s);if(!out[m]){std::string name=std::string(argv[2])+"_"+std::to_string(m)+".bin";out[m]=fopen(name.c_str(),"wb");if(!out[m])return 6;setvbuf(out[m],nullptr,_IOFBF,1<<20);}Q q{t,bid,ask};fwrite(&q,sizeof q,1,out[m]);++count;}p=e+1;}rem=end-p;if(rem>4096)return 7;memmove(b.data(),p,rem);}for(auto f:out)if(f)fclose(f);gzclose(g);fprintf(stderr,"%s %lld\n",argv[2],count);}
