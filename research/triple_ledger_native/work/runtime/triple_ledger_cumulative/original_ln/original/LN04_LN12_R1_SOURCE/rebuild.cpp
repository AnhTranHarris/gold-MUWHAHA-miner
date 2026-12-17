#include "geometry.hpp"
#include <limits>
constexpr int STRUCT=360, GEOM=112;
static void features(Observer& obs,Market& geo,I t,I dt,float* x,float* y){
 float g[B];geo.feat(t,g);obs.features(x,t,dt);int k=NF,j=0;
 for(int i=0;i<8;i++){for(int z=0;z<8;z++)x[k++]=g[8*i+z];for(int z=0;z<14;z++)x[k++]=g[G+14*i+z];for(int z=0;z<6;z++)x[k++]=g[F+6*i+z];for(int z=0;z<4;z++)x[k++]=g[224+12*i+z];}
 for(int i:{0,2,4,6}){for(int z=0;z<8;z++)y[j++]=g[8*i+z];for(int z=0;z<14;z++)y[j++]=g[G+14*i+z];for(int z=0;z<6;z++)y[j++]=g[F+6*i+z];}
 if(k!=STRUCT||j!=GEOM)throw runtime_error("feature width");for(int i=0;i<STRUCT;i++)if(!isfinite(x[i]))throw runtime_error("nonfinite struct");for(int i=0;i<GEOM;i++)if(!isfinite(y[i]))throw runtime_error("nonfinite geometry");
}
int main(int argc,char**argv){try{
 if(argc<3)return 2;string mode=argv[2];bool train=mode=="train",score=mode=="score",probe=mode=="probe";if((train&&argc!=4)||(score&&argc!=5)||(probe&&argc!=3)||(!train&&!score&&!probe))return 2;
 vector<Target> ts;Forest a,b;if(train){ifstream in(argv[3]);Target v;while(in>>v.id>>v.ord>>v.t>>v.exit>>v.side)ts.push_back(v);if(!in.eof()||ts.empty()||!is_sorted(ts.begin(),ts.end(),[](auto&l,auto&r){return l.t<r.t;}))return 3;}if(score){a.read(argv[3]);b.read(argv[4]);if(a.cls!=3||b.cls!=3)return 3;}
 gzFile gz=gzopen(argv[1],"rb");if(!gz)return 4;gzbuffer(gz,1<<20);char line[512];if(!gzgets(gz,line,sizeof(line)))return 5;
 auto read=[&](Q&q){if(!gzgets(gz,line,sizeof(line)))return false;char*p=line,*e;I sec=strtoll(p,&e,10);if(e==p||*e!=',')throw runtime_error("sec");p=e+1;q.t=strtoll(p,&e,10);if(e==p||*e!=',')throw runtime_error("msc");p=e+1;double bid=strtod(p,&e);if(e==p||*e!=',')throw runtime_error("bid");p=e+1;double ask=strtod(p,&e);if(e==p||!isfinite(bid)||!isfinite(ask)||bid<=0||ask<bid||ask>1e7)throw runtime_error("ask");q.b=llround(bid*100);q.a=llround(ask*100);if(sec!=q.t/1000||q.b<=0||q.a<q.b)throw runtime_error("bad quote");return true;};
 Q q,last;if(!read(q))return 5;Observer obs;Market geo;double origin=.5*(q.b+q.a);I rows=0,grid=-1,prior=-1,candidates=0,sampled=0;size_t head=0;setvbuf(stdout,nullptr,_IOFBF,1<<20);
 while(true){I t=q.t;do{last=q;obs.push(q);rows++;if(!read(q)){q.t=-1;break;}if(q.t<t)throw runtime_error("time order");}while(q.t==t);geo.push(t,.5*(last.b+last.a)-origin,last.a-last.b);if(q.t<0)break;if(t/250==grid)continue;grid=t/250;candidates++;I dt=prior<0?0:t-prior;prior=t;
 int32_t label=0,w=1;if(train){while(head<ts.size()&&ts[head].t<q.t-1000)head++;I best=1001;for(size_t j=head;j<ts.size()&&ts[j].t<=q.t+1000;j++){I d=llabs(ts[j].t-q.t);if(d<best){best=d;label=ts[j].side>0?1:2;}}w=label?4:64;if(mix(uint64_t(t)^uint64_t(rows))%w)continue;}
 float x[STRUCT],y[GEOM];features(obs,geo,t,dt,x,y);fwrite(&t,8,1,stdout);fwrite(&q.t,8,1,stdout);if(score){double p[3],r[3];a.score(x,p);b.score(y,r);float out[4]={float(p[1]),float(p[2]),float(r[1]),float(r[2])};fwrite(out,4,4,stdout);}else{if(train){fwrite(&label,4,1,stdout);fwrite(&w,4,1,stdout);}fwrite(x,4,STRUCT,stdout);fwrite(y,4,GEOM,stdout);}sampled++;}
 if(gzclose(gz)!=Z_OK||ferror(stdout))return 6;fprintf(stderr,"quotes=%lld candidates=%lld emitted=%lld\n",(long long)rows,(long long)candidates,(long long)sampled);return 0;}catch(const exception&e){fprintf(stderr,"%s\n",e.what());return 7;}}
