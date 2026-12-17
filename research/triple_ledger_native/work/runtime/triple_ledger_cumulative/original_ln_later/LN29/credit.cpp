#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cmath>
int main(int argc,char**argv){if(argc!=8)return 2;double pc=std::atof(argv[1]),nc=std::atof(argv[2]),ac=std::atof(argv[3]),boost=std::atof(argv[6]);int64_t cd=std::atoll(argv[4]),maxage=std::atoll(argv[7]);int cap=std::atoi(argv[5]),credit=0,count=0;int64_t last=-1000000000000000LL,ct=last,minute=-1,t;int32_t i=0;while(fread(&t,8,1,stdin)==1){int8_t p,old;float q[2],sub[2];if(fread(&p,1,1,stdin)!=1||fread(&old,1,1,stdin)!=1||fread(q,4,2,stdin)!=2||fread(sub,4,2,stdin)!=2)return 3;int64_t mi=t/60000;if(mi!=minute){count=0;minute=mi;}if(t-ct>maxage)credit=0;int8_t s=0,ch=0;if(p!=0){int d=p==1?0:1;if(q[d]>=pc&&t-last>=cd){s=p;}else{credit=std::min(cap,credit+1);ct=t;}}else if(credit>0&&t-last>=cd){double w=boost*(count?1.:.2);double a=q[0]+w*sub[0],b=q[1]+w*sub[1];if(std::max(a,b)>=(old?ac:nc)){s=a>=b?1:-1;ch=old?2:1;credit--;}}if(s!=0){if(fwrite(&i,4,1,stdout)!=1||fwrite(&s,1,1,stdout)!=1||fwrite(&ch,1,1,stdout)!=1)return 4;last=t;count++;}i++;}return ferror(stdin)||ferror(stdout)?5:0;}
