from pathlib import Path
s=Path('kernel.cpp').read_text().replace('#include "observer.hpp"','#include "observer.hpp"\n#include "graph.hpp"')
s=s[:s.index('struct TrainRow')]+r'''
struct Group {I t;int firstb,firsta,lastb,lasta,maxb,mina,segment;};
struct Sample {I t,fill;int ix,y,w;float step[8],x[B];};
struct Output {I t,fill;int y,w;float x[B];float aux[8][5];};
constexpr int BL=64;constexpr I horizons[]={5000,10000,15000,20000,30000,45000,60000,180000};
int main(int argc,char**argv){if(argc<4)return 2;bool train=string(argv[2])=="train";vector<Target> ts;array<Graph,2> fs;if(train){ifstream in(argv[3]);Target a;while(in>>a.id>>a.ord>>a.t>>a.exit>>a.side)ts.push_back(a);if(ts.empty())return 3;}else{if(argc!=5)return 2;for(int j=0;j<2;j++)fs[j].read(argv[3+j]);}
gzFile z=gzopen(argv[1],"rb");if(!z)return 4;gzbuffer(z,1<<20);char l[512];gzgets(z,l,512);Q q,last;auto read=[&](Q&k){if(!gzgets(z,l,512))return false;char*p=l,*e;I sec=strtoll(p,&e,10);p=e+1;k.t=strtoll(p,&e,10);p=e+1;k.b=llround(strtod(p,&e)*100);p=e+1;k.a=llround(strtod(p,&e)*100);if(sec!=k.t/1000||k.b<=0||k.a<k.b)throw runtime_error("bad quote");return true;};if(!read(q))return 5;Market market;double origin=.5*(q.b+q.a);I rows=0,grid=-1,cand=0,sampled=0;size_t ix=0;vector<Group> groups;vector<Sample> samples;if(train){groups.reserve(10000000);samples.reserve(40000);}int seg=0;I prev=-1;
struct Row{I t,fill;float x[B];float out[4];};vector<Row> batch;batch.reserve(8192);auto flush=[&](){
#pragma omp parallel for schedule(static) num_threads(4)
for(size_t i=0;i<batch.size();i++){auto&r=batch[i];double p[3];for(int j=0;j<2;j++){fs[j].score(r.x,p);r.out[2*j]=p[1];r.out[2*j+1]=p[2];}}for(auto&r:batch){fwrite(&r.t,8,1,stdout);fwrite(&r.fill,8,1,stdout);fwrite(r.out,4,4,stdout);}batch.clear();};setvbuf(stdout,nullptr,_IOFBF,1<<20);
while(true){I t=q.t;Group g{t,int(q.b),int(q.a),int(q.b),int(q.a),int(q.b),int(q.a),seg};if(prev>=0&&t-prev>30000)g.segment=++seg;prev=t;do{last=q;g.maxb=max(g.maxb,int(q.b));g.mina=min(g.mina,int(q.a));rows++;if(!read(q)){q.t=-1;break;}if(q.t<t)throw runtime_error("time order");}while(q.t==t);g.lastb=last.b;g.lasta=last.a;if(train)groups.push_back(g);market.push(t,.5*(last.b+last.a)-origin,last.a-last.b);if(q.t<0)break;if(t/250==grid)continue;grid=t/250;cand++;if(train){while(ix+1<ts.size()&&abs(ts[ix+1].t-q.t)<=abs(ts[ix].t-q.t))ix++;int label=abs(ts[ix].t-q.t)<=1000?(ts[ix].side>0?1:2):0;int w=label?4:64;if(mix(uint64_t(t)^uint64_t(rows))%w)continue;if(sampled++%4)continue;Sample p{};p.t=t;p.fill=q.t;p.ix=groups.size();p.y=label;p.w=w*4;for(int i=0;i<8;i++)p.step[i]=market.s[i].step;market.feat(t,p.x);samples.push_back(p);}else{Row r;r.t=t;r.fill=q.t;market.feat(t,r.x);batch.push_back(r);if(batch.size()==8192)flush();}}
if(!train)flush();else{
 int nb=(groups.size()+BL-1)/BL;vector<int> mx(nb,INT_MIN),mn(nb,INT_MAX);for(size_t i=0;i<groups.size();i++){mx[i/BL]=max(mx[i/BL],groups[i].maxb);mn[i/BL]=min(mn[i/BL],groups[i].mina);}
 vector<Output> out(samples.size());
#pragma omp parallel for schedule(dynamic,64) num_threads(2)
 for(size_t j=0;j<samples.size();j++){auto &s=samples[j];auto &r=out[j];r.t=s.t;r.fill=s.fill;r.y=s.y;r.w=s.w;copy(s.x,s.x+B,r.x);auto &f=groups[s.ix];if(f.t!=s.fill)abort();for(int h=0;h<8;h++){auto *a=r.aux[h];a[0]=0;I end=f.t+horizons[h];int e=int(upper_bound(groups.begin()+s.ix,groups.end(),end,[](I t,const Group&g){return t<g.t;})-groups.begin())-1;if(e<s.ix||groups[e].t<end-2000||groups[e].segment!=f.segment)continue;double step=max(10.,double(s.step[h]));double up=f.firsta+step,dn=f.firstb-step;int peak=INT_MIN,trough=INT_MAX,hit=0;bool found=false;for(int k=s.ix;k<=e;){if(k%BL==0&&k+BL-1<=e&&(found||(mx[k/BL]<up&&mn[k/BL]>dn))){peak=max(peak,mx[k/BL]);trough=min(trough,mn[k/BL]);k+=BL;continue;}auto &v=groups[k];peak=max(peak,v.maxb);trough=min(trough,v.mina);if(!found&&(v.maxb>=up||v.mina<=dn)){hit=v.maxb>=up&&v.mina<=dn?2:v.maxb>=up?1:-1;found=true;}k++;}a[0]=1;a[1]=hit;double ret=.5*(groups[e].lastb+groups[e].lasta-f.firstb-f.firsta)/step;a[2]=tanh(ret);a[3]=tanh((max(0,peak-f.firsta)-max(0,f.firstb-trough))/step);a[4]=log1p((max(0,peak-f.firsta)+max(0,f.firstb-trough))/step);}}
 for(auto&r:out)fwrite(&r,sizeof(r),1,stdout);
}
if(gzclose(z)!=Z_OK)return 6;fprintf(stderr,"rows=%lld candidates=%lld sampled=%zu\n",(long long)rows,(long long)cand,samples.size());}
'''
Path('aux.cpp').write_text(s)
