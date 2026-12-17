#define AOVL8_SCAN_LIBRARY
#include "src/AOVL30_v8/scan.cpp"
int main(int argc,char**argv){auto q=load<Q>(argv[1]);ofstream out(argv[2],ios::binary);int64_t bucket=-1,last=INT64_MIN/2;int mid=0,n=0;for(int i=0;i+1<(int)q.size();++i){int64_t b=q[i].t/30000;int m=q[i].b+q[i].a;bool clock=b!=bucket,event=q[i].t-last>=15000&&(last<0||abs(m-mid)>=200);if(clock)bucket=b;if(event){last=q[i].t;mid=m;}if(clock||event){Row r{};r.dt=q[i].t;r.t=q[i+1].t;r.f=i+1;auto g=peak(q,r.f);r.valid=g.valid;r.y[0]=g.y[0];r.y[1]=g.y[1];out.write((char*)&r,sizeof r);n++;}}cout<<n<<endl;}
