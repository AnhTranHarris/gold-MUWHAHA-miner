#include <cstdint>
#include <cstdio>
#include <algorithm>
#include <vector>
#include <climits>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
using namespace std;
struct Q{int64_t t;int32_t b,a;};
struct R{int32_t f,e,s;};
// 0..15 recorded path; 16..39 common 30s; 40..59 diagnostic causal policy outcomes (sentinel INT_MIN)
constexpr int W=60,NA=INT_MIN;
int main(int argc,char**argv){if(argc!=4)return 2;int fd=open(argv[1],O_RDONLY);struct stat st{};if(fd<0||fstat(fd,&st))return 3;auto q=(const Q*)mmap(nullptr,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);int n=st.st_size/sizeof(Q);FILE* in=fopen(argv[2],"rb"),*out=fopen(argv[3],"wb");if(!in||!out)return 4; R r;while(fread(&r,sizeof(r),1,in)==1){int x[W];fill(x,x+W,NA);int f=r.f,e=r.e,s=r.s;if(f<0||f>=n||e>=n||s<0||s>1)return 5;auto pnl=[&](int j){return s?q[f].b-q[j].a-2:q[j].b-q[f].a-2;};auto age=[&](int j){return int(q[j].t-q[f].t);};auto sidepx=[&](int j){return s?q[j].a:q[j].b;};
if(e>f){int hi=pnl(f),lo=hi,dd=0,peak=f,first=-1,minpre=hi,ret=0,cross=0,gap=0,turn=0,prevdir=0;for(int j=f+1;j<=e;j++){int p=pnl(j);if(p>hi){hi=p;peak=j;}lo=min(lo,p);dd=max(dd,hi-p);if(first<0){minpre=min(minpre,p);if(p>0)first=j;}if(p>0&&pnl(j-1)<=0)cross++;if(p<=0&&pnl(j-1)>0)ret++;gap=max(gap,age(j)-age(j-1));int d=(sidepx(j)>sidepx(j-1))-(sidepx(j)<sidepx(j-1));if(d&&prevdir&&d!=prevdir)turn++;if(d)prevdir=d;}
x[0]=pnl(e);x[1]=hi;x[2]=lo;x[3]=dd;x[4]=age(peak);x[5]=first<0?-1:age(first);x[6]=minpre;x[7]=hi-pnl(e);x[8]=age(e)-age(peak);x[9]=gap;x[10]=cross;x[11]=ret;x[12]=turn;x[13]=age(e);x[14]=pnl(f);x[15]=e-f+1;}
int z=f+1,prev=f;bool valid=true;for(;z<n&&q[z].t-q[f].t<=30000;z++){if(q[z].t-q[prev].t>2000)valid=false;prev=z;}if(z>=n||z==f+1||q[z].t-q[prev].t>2000)valid=false;x[16]=valid;if(!valid){fwrite(x,sizeof(x),1,out);continue;}
int hi=NA,lo=pnl(f),first=-1,peak=-1,minpre=lo,dd=0;int h15=NA,mark15=NA,first15=-1,first5=-1,mark5=pnl(f),mark10=pnl(f),mark20=pnl(f);int best15idx=-1;int wins=0,ret=0,positive=0;int stop[4]={30,50,100,200};int tr[4]={20,50,100,150};int trailstart[4]={20,50,100,200};int trailgap[4]={10,25,50,100};int req[20];fill(req,req+20,-1);int terminal=-1;
for(int j=f+1;j<z;j++){int p=pnl(j),a=age(j);if(p>hi){hi=p;peak=j;}lo=min(lo,p);dd=max(dd,hi-p);if(first<0){minpre=min(minpre,p);if(p>0)first=j;}if(a<=5000){mark5=p;if(p>0&&first5<0)first5=j;}if(a<=10000)mark10=p;if(a<=15000){mark15=p;if(p>h15){h15=p;best15idx=j;}if(p>0&&first15<0)first15=j;}if(a<=20000)mark20=p;if(p>0)positive++;if(p>0&&pnl(j-1)<=0)wins++;if(p<=0&&pnl(j-1)>0)ret++;
if(a>=28000&&terminal<0)terminal=j; // observed request at >=28s, next quote fill only
for(int k=0;k<4;k++){if(req[k]<0&&p<=-stop[k])req[k]=j;if(req[4+k]<0&&p>=tr[k])req[4+k]=j;if(req[8+k]<0&&hi>=trailstart[k]&&hi-p>=trailgap[k])req[8+k]=j;}
if(req[12]<0&&a>=5000&&p<=0)req[12]=j;if(req[13]<0&&a>=10000&&p<=0)req[13]=j;if(req[14]<0&&a>=15000&&p<=0)req[14]=j;if(req[15]<0&&a>=15000)req[15]=j;if(req[16]<0&&hi>0&&p<=0)req[16]=j;if(req[17]<0&&p>0)req[17]=j;if(req[18]<0&&hi>=50&&hi-p>=25)req[18]=j;if(req[19]<0&&hi>=100&&hi-p>=50)req[19]=j;
}
x[17]=hi;x[18]=lo;x[19]=first<0?-1:age(first);x[20]=age(peak);x[21]=minpre;x[22]=dd;x[23]=h15;x[24]=mark15;x[25]=pnl(z-1);x[26]=mark5;x[27]=mark10;x[28]=mark20;x[29]=wins;x[30]=ret;x[31]=positive;x[32]=z-f-1;x[33]=best15idx<0?-1:age(best15idx);x[34]=first5<0?-1:age(first5);x[35]=first15<0?-1:age(first15);x[36]=terminal>=0&&terminal+1<z?pnl(terminal+1):NA;x[37]=e>f&&e<z?hi-pnl(e):NA;x[38]=e>f&&e<z?age(e):NA;x[39]=q[f].a-q[f].b;
for(int k=0;k<20;k++){int j=req[k];if(terminal>=0&&(j<0||terminal<j))j=terminal;if(j>=0&&j+1<z)x[40+k]=pnl(j+1);}fwrite(x,sizeof(x),1,out);}
fclose(in);fclose(out);munmap((void*)q,st.st_size);close(fd);}
