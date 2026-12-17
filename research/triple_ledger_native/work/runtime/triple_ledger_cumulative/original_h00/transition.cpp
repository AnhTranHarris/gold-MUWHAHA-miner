#include <cstdio>
#include <cstdint>
#include <climits>
#include <algorithm>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;
struct Q{int64_t t;int32_t b,a;};struct R{int32_t f,e,s;};constexpr int W=42,NA=INT_MIN;
int main(int ac,char**av){if(ac!=4)return 1;int fd=open(av[1],O_RDONLY);struct stat st{};if(fd<0||fstat(fd,&st))return 2;auto q=(const Q*)mmap(nullptr,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);int n=st.st_size/sizeof(Q);FILE* in=fopen(av[2],"rb"),*out=fopen(av[3],"wb");if(!in||!out)return 3;R r;while(fread(&r,sizeof r,1,in)==1){int x[W];fill(x,x+W,NA);int f=r.f,e=r.e,s=r.s;if(f<0||f>=n||e>=n)return 4;auto p=[&](int j){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;};auto age=[&](int j){return q[j].t-q[f].t;};int j=f+1;bool v=true;for(;j<n&&age(j)<=30000;j++)if(q[j].t-q[j-1].t>2000)v=false;if(j>=n||j==f+1||q[j].t-q[j-1].t>2000)v=false;x[0]=v;int H[4]={5000,10000,15000,20000};int init=p(f),high=init,firstpos=-1;for(int k=0;k<4;k++){x[1+7*k]=init;x[2+7*k]=init;x[3+7*k]=init;x[4+7*k]=NA;x[5+7*k]=NA;x[6+7*k]=-1;x[7+7*k]=-1;}
if(v){for(int i=f+1;i<j;i++){int y=p(i),a=age(i);high=max(high,y);if(y>0&&firstpos<0)firstpos=i;for(int k=0;k<4;k++){int off=1+7*k;if(a<=H[k]){x[off]=y;x[off+1]=max(x[off+1],y);x[off+2]=min(x[off+2],y);}else{x[off+3]=max(x[off+3],y);x[off+4]=(x[off+4]==NA?y:min(x[off+4],y));if(y>0&&x[off+5]<0)x[off+5]=a-H[k];if(y>=x[off+1]+20&&x[off+6]<0)x[off+6]=a-H[k];}}
if(e>f&&e<j&&i>e){x[29]=max(x[29],y);x[30]=x[30]==NA?y:min(x[30],y);if(y>0&&x[31]==NA)x[31]=int(age(i)-age(e));if(y>p(e)&&x[32]==NA)x[32]=int(age(i)-age(e));}}
}
if(e>f){int hi=init,act[4]={20,50,100,200},gap[4]={10,25,50,100};for(int i=f+1;i<=e;i++){int y=p(i);hi=max(hi,y);for(int k=0;k<4;k++)if(x[33+k]==NA&&hi>=act[k]&&hi-y>=gap[k])x[33+k]=int(age(i));if(x[37]==NA&&y<=-30)x[37]=int(age(i));if(x[38]==NA&&y<=-50)x[38]=int(age(i));if(x[39]==NA&&y<=-100)x[39]=int(age(i));}x[40]=age(e);x[41]=p(e);}
fwrite(x,sizeof x,1,out);}fclose(in);fclose(out);munmap((void*)q,st.st_size);close(fd);}
