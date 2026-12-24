#include "clean_geometry.hpp"
#include "inherited_geometry.hpp"
#include "cooperative_path.hpp"
#include "rolling_broad_path.hpp"
#include "inherited_r123.hpp"
#include <cstring>
#include <iomanip>
#include <dlfcn.h>
#include <memory>
constexpr int G=10,DG=1714,T=8, Y=2*T;
constexpr int widths[G]={228,324,180,192,72,64,60,370,84,140};
constexpr int sourceBits=22;
static_assert(228+324+180+192+72+64+60+370+84+140==DG);
constexpr double ENTRY_COST=.02;
struct Teacher {bool valid=false;float y[Y]{};double abspeak[2]{-1e30,-1e30},robust[2]{-1e30,-1e30},minv[2]{1e30,1e30};};
double executable(int s,Q fill,Q q){return .01*(s?fill.b-q.a:q.b-fill.a)-ENTRY_COST;}
// Offline only: next physical quote, strict 15–30s requests and latency robustness.
Teacher teacher(const Q*q,size_t n,size_t d){
 Teacher z;size_t f=d+1;if(f>=n||q[f].t-q[d].t>2000)return z;I end=q[f].t+30000;size_t w=f+1;
 for(;w<n&&q[w].t<=end;w++){if(q[w].t-q[w-1].t>2000)return z;for(int s=0;s<2;s++)z.minv[s]=min(z.minv[s],executable(s,q[f],q[w]));}
 if(w>=n||q[w].t-q[w-1].t>2000)return z;
 size_t k250=f+1,k1000=f+1;for(size_t j=f+1;j<w;j++){if(q[j].t<q[f].t+15000||j+1>=w||q[j+1].t>=end)continue;while(k250<=j||(k250<w&&q[k250].t<q[j].t+250))++k250;while(k1000<=j||(k1000<w&&q[k1000].t<q[j].t+1000))++k1000;
 for(int s=0;s<2;s++){double p=executable(s,q[f],q[j+1]);z.abspeak[s]=max(z.abspeak[s],p);if(k250<w&&k1000<w&&q[k250].t<end&&q[k1000].t<end)z.robust[s]=max(z.robust[s],min({p,executable(s,q[f],q[k250]),executable(s,q[f],q[k1000])}));}}
 if(z.abspeak[0]<-1e20||z.robust[0]<-1e20)return z;z.valid=true;for(int s=0;s<2;s++){auto*y=z.y+s*T;double a=z.abspeak[s];y[0]=clip(a,-20,40);y[1]=a>=1.5;y[2]=a>=3;y[3]=a>=5;y[4]=a==z.abspeak[1-s]?.5:a>z.abspeak[1-s];y[5]=clip(-z.minv[s],0,40);y[6]=z.minv[s]<-3&&a<1.5;y[7]=clip(z.robust[s],-20,40);}return z;
}
struct Frame{array<float,DG>x{};array<float,18> legacy{};int sources=0,primary=0;bool eligible=false;};
// Research extraction may construct the sealed legacy reference independently;
// the operational owner is compiled fail-closed against the shared native ABI.
struct SharedHeritage{
 const Q*data;size_t n=0;int mask=0;I base=0;size_t peakQuotes=0;
 using Advance=int(*)(const Q*,int,int*);using Read=int(*)(const Q*,int,float*);
 using Stat=uint64_t(*)(int);
 void*handle=nullptr;Advance feed=nullptr;Read read=nullptr;Stat stat=nullptr;
 unique_ptr<R123Geometry> reference;
 explicit SharedHeritage(const Q*q):data(q){
  const char*path=getenv("TL_SHARED_GEOMETRY");
  if(path){handle=dlopen(path,RTLD_NOW|RTLD_LOCAL);if(!handle)throw runtime_error(dlerror());
   auto config=reinterpret_cast<void(*)(int)>(dlsym(handle,"rolling_config"));
   feed=reinterpret_cast<Advance>(dlsym(handle,"rolling_broad_advance"));
   read=reinterpret_cast<Read>(dlsym(handle,"rolling_broad_read"));
   stat=reinterpret_cast<Stat>(dlsym(handle,"rolling_shared_stat"));
   if(!config||!feed||!read||!stat)throw runtime_error("shared market ABI");config(2);
  }else{
#ifdef TL_SHARED_MARKET_REQUIRED
   throw runtime_error("shared market owner required");
#else
   reference=make_unique<R123Geometry>();
#endif
  }
 }
 ~SharedHeritage(){if(handle)dlclose(handle);}
 void advance(Q q){++n;if(reference){reference->advance(q);mask=reference->mask;base=reference->base;peakQuotes=reference->peakQuotes;return;}
  int meta[2];if(!feed(data,int(n),meta))throw runtime_error("shared market frontier");mask=meta[0];base=meta[1];peakQuotes=max(peakQuotes,n-size_t(base));}
 array<float,228> feature()const{if(reference)return reference->feature();array<float,228>x{};if(!read(data,int(n),x.data()))throw runtime_error("shared market feature");return x;}
};
struct DataPlane{
 Market prior;SharedHeritage heritage;rolling_broad::Owner path_owner;uint64_t v15_reuse=0,v16_reuse=0;const Q* data=nullptr;size_t cursor=0;bool first=true;size_t original=0,priorN=0,unionN=0;long long sourceN[24]{};
 DataPlane(const Q*p):heritage(p),data(p){}
 ~DataPlane(){fprintf(stderr,"ROLLING_BROAD_PATH decisions=%llu raw_increments=%llu block_builds=%llu cached_block_deliveries=%llu fixed_bytes=%zu V15_shared_windows=%llu V16_shared_windows=%llu\n",(unsigned long long)path_owner.queries,(unsigned long long)path_owner.raw,(unsigned long long)path_owner.builds,(unsigned long long)path_owner.hits,sizeof(path_owner),(unsigned long long)v15_reuse,(unsigned long long)v16_reuse);}
 bool next(Q q){prior.advance(q);heritage.advance(q);if(!first)++cursor;first=false;bool a=prior.events!=0,b=heritage.mask!=0;priorN+=a;original+=b;unionN+=a||b;return a||b;}
 Frame make(InheritedBank*bank,bool eligible){
  Frame f;f.sources=prior.events;f.primary=heritage.mask;f.eligible=eligible;auto h=heritage.feature();copy(h.begin(),h.end(),f.x.begin());array<SamplePath16,8> shared{};auto g=prior.features(&shared);copy(g.begin(),g.end(),f.x.begin()+228);
  // Every exact received source geometry evaluated once per union decision. No copied
  // prefix vectors, no full-tape access in decision functions; the span ends at cursor.
  auto q=std::span<const Q>(data+heritage.base,cursor-heritage.base+1);int d=q.size()-1;float*p=f.x.data()+228+324;
  inherited_V6::feat(q,d,p);p+=180;inherited_V7::features(q,d,p);p+=192;path_owner.features(data,heritage.base,cursor,p,p+72,p+72+64,p+72+64+60+320);p+=72+64+60;inherited_V11::trajectory(q,d,p,false);p+=370;inherited_V15::feature(q,d,p,&shared,heritage.base,&v15_reuse);p+=84;inherited_V16::feature(q,d,p,&shared,heritage.base,&v16_reuse);p+=140;
  if(p!=f.x.data()+DG)throw runtime_error("geometry width");if(bank&&eligible)f.legacy=bank->predict(h.data());return f;
 }
};
struct TrainRow{array<float,DG>x;float y[Y];float meta[4];};
static_assert(sizeof(TrainRow)==(DG+Y+4)*4);
float transform(float x){if(!isfinite(x))throw runtime_error("nonfinite source coordinate");return x/(1+abs(x));}
int sourceGroup(int mask,int primary){if(primary)return 1;if(mask&3)return 2;if(mask&252)return 3;if(mask&((4095)<<8))return 4;return 5;}
void extract(Tape&t,const string&receipt,size_t limit){
 DataPlane p(t.q);size_t rows=0,invalid=0,by[6]{};auto start=chrono::steady_clock::now();for(size_t i=0;i<limit;i++){if(!p.next(t.q[i]))continue;auto y=teacher(t.q,limit,i);if(!y.valid){++invalid;continue;}auto f=p.make(nullptr,false);TrainRow row{};for(int k=0;k<DG;k++)row.x[k]=transform(f.x[k]);copy(y.y,y.y+Y,row.y);row.meta[0]=sourceGroup(f.sources,f.primary);row.meta[1]=f.primary;row.meta[2]=f.sources;row.meta[3]=float(i);if(fwrite(&row,sizeof(row),1,stdout)!=1)throw runtime_error("row write");++rows;++by[int(row.meta[0])];}
 if(fflush(stdout))throw runtime_error("training flush");ofstream o(receipt);o<<"{\"quotes\":"<<limit<<",\"union_offers\":"<<p.unionN<<",\"prior_offers\":"<<p.priorN<<",\"original_clock_offers\":"<<p.original<<",\"valid_teacher\":"<<rows<<",\"censored\":"<<invalid<<",\"peak_market_quotes\":"<<p.heritage.peakQuotes<<",\"seconds\":"<<chrono::duration<double>(chrono::steady_clock::now()-start).count()<<",\"source_counts\":[";for(int k=1;k<=5;k++)o<<(k>1?",":"")<<by[k];o<<"]}\n";
}
struct Head{int width=0;vector<float>w;array<double,Y> eval(const float*x)const{array<double,Y>r{};for(int k=0;k<Y;k++){auto*p=w.data()+k*(width+1);double v=p[0];for(int j=0;j<width;j++)v+=double(p[j+1])*x[j];r[k]=v;}return r;}};
struct Additive{
 array<Head,G>group;array<Head,5>special;float weights[G][T]{};bool calibrated=false;
 explicit Additive(string file){ifstream in(file,ios::binary);int32_t n=0;in.read((char*)&n,4);if(n!=G+5)throw runtime_error("model groups");
 auto read=[&](Head&h,int expect){int32_t z;in.read((char*)&z,4);if(!in||z!=expect)throw runtime_error("head width");h.width=z;h.w.resize(Y*(z+1));if(!in.read((char*)h.w.data(),h.w.size()*4))throw runtime_error("head bytes");};
 for(int k=0;k<G;k++)read(group[k],widths[k]);for(auto&h:special)read(h,324);if(in.peek()!=EOF)throw runtime_error("model trailing bytes");for(auto&row:weights)for(auto&v:row)v=.08f;if(const char*on=getenv("TL_CALIBRATED");on&&string(on)=="1"){calibrated=true;ifstream w(file+".weights",ios::binary);if(!w.read((char*)weights,sizeof(weights))||w.peek()!=EOF)throw runtime_error("cooperation weights");for(int j=0;j<T;j++){double sum=0;for(int k=0;k<G;k++){double a=weights[k][j];if(!isfinite(a)||a<=0)throw runtime_error("cooperation weight");sum+=a;}if(abs(sum-.8)>1e-5)throw runtime_error("cooperation weight sum");}}}
 // Distinct geometry heads predict both absolute side economics and competing targets.
 // Each role retains its own output. Max loss cannot veto or shrink the opportunity count.
 array<double,Y> predict(Frame&f)const{for(auto&v:f.x)v=transform(v);array<double,Y>y{};int off=0;for(int k=0;k<G;k++){auto z=group[k].eval(f.x.data()+off);off+=widths[k];for(int j=0;j<Y;j++)y[j]+=(calibrated?double(weights[k][j%T]):.08)*z[j];}
 auto z=special[sourceGroup(f.sources,f.primary)-1].eval(f.x.data()+228);for(int j=0;j<Y;j++)y[j]+=.20*z[j];for(int s=0;s<2;s++)for(int k:{1,2,3,4,6})y[s*T+k]=clip(y[s*T+k],0,1);return y;}
};
// Two virtual ledger channels, strictly matured, independently updated.
// Actual realized settlement is intentionally not manufactured during directional training.
struct DirectionBooks{
 struct Ticket{I decision;Q fill{},last{};bool started=false,valid=true;int grp=0;double pred[2]{},peak[2]={-1e30,-1e30},low[2]={1e30,1e30};};
 struct V{I fill;int grp;double profit[2],loss[2];};
 deque<Ticket> pending;deque<V> mature;double er[6][2]{},ad[6][2]{};int n[6]{};size_t published=0,peakPending=0;
 void publish(const V&v,int sign){for(int k:{0,v.grp}){n[k]+=sign;for(int s=0;s<2;s++){er[k][s]+=sign*v.profit[s];ad[k][s]+=sign*v.loss[s];}}}
 void advance(Q q){
  for(auto&v:pending){if(!v.started){v.started=true;v.fill=v.last=q;if(q.t-v.decision>2000)v.valid=false;continue;}if(q.t-v.last.t>2000)v.valid=false;I age=q.t-v.fill.t;if(age<=30000){for(int s=0;s<2;s++){double a=executable(s,v.fill,q);v.low[s]=min(v.low[s],a);if(v.last.t>=v.fill.t+15000&&age<30000)v.peak[s]=max(v.peak[s],a);}v.last=q;}}
  while(!pending.empty()&&pending.front().started&&q.t>pending.front().fill.t+30000){auto&v=pending.front();if(v.valid&&v.peak[0]>-1e20&&v.fill.t>=q.t-TTL){V m{};m.fill=v.fill.t;m.grp=v.grp;for(int s=0;s<2;s++){m.profit[s]=clip(v.peak[s]-v.pred[s],-4,4);m.loss[s]=(v.low[s]<-3&&v.peak[s]<1.5);}publish(m,1);mature.push_back(m);++published;}pending.pop_front();}
  while(!mature.empty()&&mature.front().fill<q.t-TTL){publish(mature.front(),-1);mature.pop_front();}
 }
 void add(I t,int grp,double a,double b){Ticket z{};z.decision=t;z.grp=grp;z.pred[0]=a;z.pred[1]=b;pending.push_back(z);peakPending=max(peakPending,pending.size());}
 double profit(int g,int s)const{return .12*er[0][s]/(n[0]+12.)+.12*er[g][s]/(n[g]+8.);}
 double loss(int g,int s)const{return .12*ad[0][s]/(n[0]+12.)+.12*ad[g][s]/(n[g]+8.);}
};
struct Decision{int32_t ordinal,mask,primary,chosen,raw,legacy,cooperative,adaptive,lossCorrected;float scores[2];};static_assert(sizeof(Decision)==44);
int better(double a,double b){return b>a?1:0;}
struct Grade{size_t n=0,correct=0,high=0,highCorrect=0,zone=0,oracleZone=0,exclusive=0,exclusiveCorrect=0,tie=0;double sum=0,oracle=0,robust=0,robustOracle=0;void add(const Teacher&t,int s){if(s<0)return;double b=max(t.abspeak[0],t.abspeak[1]);double v=t.abspeak[s];++n;correct+=v>=t.abspeak[1-s];tie+=t.abspeak[0]==t.abspeak[1];high+=b>=1.5;highCorrect+=b>=1.5&&v>=t.abspeak[1-s];zone+=v>=1.5;oracleZone+=b>=1.5;bool excl=(t.abspeak[0]>=1.5)!=(t.abspeak[1]>=1.5);exclusive+=excl;exclusiveCorrect+=excl&&v>=1.5;sum+=v;oracle+=b;robust+=t.robust[s];robustOracle+=max(t.robust[0],t.robust[1]);}
 void json(ostream&o)const{o<<"{\"n\":"<<n<<",\"correct\":"<<correct<<",\"ties\":"<<tie<<",\"high_n\":"<<high<<",\"high_correct\":"<<highCorrect<<",\"zone\":"<<zone<<",\"oracle_zone\":"<<oracleZone<<",\"exclusive\":"<<exclusive<<",\"exclusive_correct\":"<<exclusiveCorrect<<",\"virtual_peak_sum\":"<<sum<<",\"oracle_peak_sum\":"<<oracle<<",\"robust_peak_sum\":"<<robust<<",\"robust_oracle_sum\":"<<robustOracle<<"}";}
};
void replay(Tape&t,string model,string bankpath,string out,size_t limit,bool eligible,double heritageAuthority){
 Additive net(model);InheritedBank bank(bankpath);DataPlane p(t.q);DirectionBooks books;ofstream dfile(out+".dec",ios::binary);if(!dfile)throw runtime_error("decision file");auto st=chrono::steady_clock::now();
 for(size_t i=0;i<limit;i++){books.advance(t.q[i]);if(!p.next(t.q[i]))continue;bool bankReady=eligible&&t.q[i].t>=1780272000000LL;auto f=p.make(&bank,bankReady);auto y=net.predict(f);double score[2];for(int s=0;s<2;s++){auto*z=y.data()+s*T;score[s]=z[0]+.7*z[1]+.6*z[2]+.5*z[3]+.9*(z[4]-.5)+.20*z[7];}
 int raw=better(score[0],score[1]);int old=-1,coop=raw;double legacyDiff=0;if(bankReady){old=better(f.legacy[10],f.legacy[11]);legacyDiff=.25*(f.legacy[5]-f.legacy[4])+.55*(f.legacy[11]-f.legacy[10])+.20*(f.legacy[17]-f.legacy[16]);coop=better(score[0],score[1]+heritageAuthority*clip(legacyDiff,-3,3));}
 // Loss specialist is advisory only; compare bounded very small correction independently.
 int grp=sourceGroup(f.sources,f.primary);double ap=score[0]+books.profit(grp,0),bp=score[1]+heritageAuthority*clip(legacyDiff,-3,3)+books.profit(grp,1);int adapt=better(ap,bp);
 double lossDiff=.10*(y[T+6]-y[6])+.02*(y[T+5]-y[5])+books.loss(grp,1)-books.loss(grp,0);int loss=better(ap,bp-clip(lossDiff,-.25,.25));
 books.add(t.q[i].t,grp,y[0],y[T]);Decision d{int(i),f.sources,f.primary,adapt,raw,old,coop,adapt,loss,{float(ap),float(bp)}};dfile.write((char*)&d,sizeof(d));}
 dfile.close();double sec=chrono::duration<double>(chrono::steady_clock::now()-st).count();Grade g[5],original[5];size_t cens=0,dec=0,sw=0,rescue=0,damage=0,correctRescue=0,correctDamage=0;ifstream in(out+".dec",ios::binary);Decision d{};
 while(in.read((char*)&d,sizeof(d))){++dec;auto z=teacher(t.q,limit,d.ordinal);if(!z.valid){++cens;continue;}int s[]={d.raw,d.legacy,d.cooperative,d.adaptive,d.lossCorrected};for(int k=0;k<5;k++){g[k].add(z,s[k]);if(d.primary)original[k].add(z,s[k]);}
 if(d.lossCorrected!=d.adaptive){++sw;double a=z.abspeak[d.adaptive],b=z.abspeak[d.lossCorrected];rescue+=a<1.5&&b>=1.5;damage+=a>=1.5&&b<1.5;correctRescue+=b>a;correctDamage+=a>b;}}
 if(dec!=p.unionN)throw runtime_error("lost decision");ofstream o(out+".json");o<<setprecision(12)<<"{\"quotes\":"<<limit<<",\"offers\":"<<dec<<",\"prior_offers\":"<<p.priorN<<",\"original_clock_offers\":"<<p.original<<",\"censored\":"<<cens<<",\"legacy_eligible\":"<<(eligible?"true":"false")<<",\"runtime_s\":"<<sec<<",\"qps\":"<<limit/sec<<",\"peak_market_quotes\":"<<p.heritage.peakQuotes<<",\"virtual_maturities\":"<<books.published<<",\"peak_pending\":"<<books.peakPending<<",\"loss_switches\":"<<sw<<",\"loss_zone_rescues\":"<<rescue<<",\"loss_zone_damage\":"<<damage<<",\"loss_direction_rescues\":"<<correctRescue<<",\"loss_direction_damage\":"<<correctDamage<<",\"grades\":{";
 const char*names[]={"additive","inherited_R2","cooperative","adaptive_profit","loss_advisory"};for(int k=0;k<5;k++){if(k)o<<",";o<<"\""<<names[k]<<"\":";g[k].json(o);}o<<"},\"original_clock_grades\":{";for(int k=0;k<5;k++){if(k)o<<",";o<<"\""<<names[k]<<"\":";original[k].json(o);}o<<"}}\n";
}
int main(int argc,char**argv){try{if(argc<4)throw runtime_error("extract TAPE RECEIPT [limit] | replay TAPE MODEL ORIGINAL_MODELS OUT ELIGIBLE [limit] [authority] | qc TAPE FEATURES [limit]");string m=argv[1];if(m=="bankqc"){if(argc<5)throw runtime_error("bankqc args");ifstream f(argv[3],ios::binary);ofstream o(argv[4],ios::binary);InheritedBank b(argv[2]);array<float,228>x{};while(f.read((char*)x.data(),228*4)){auto y=b.predict(x.data());o.write((char*)y.data(),18*4);}return 0;}Tape t(argv[2]);
 if(m=="extract")extract(t,argv[3],argc>4?min(t.n,size_t(stoull(argv[4]))):t.n);
 else if(m=="replay"){if(argc<7)throw runtime_error("replay args");replay(t,argv[3],argv[4],argv[5],argc>7?min(t.n,size_t(stoull(argv[7]))):t.n,stoi(argv[6])!=0,argc>8?stod(argv[8]):.40);}
 else if(m=="qc"){size_t n=argc>4?min(t.n,size_t(stoull(argv[4]))):t.n;R123Geometry r;ofstream f(argv[3],ios::binary);for(size_t i=0;i<n;i++){r.advance(t.q[i]);if((i+1)%10000==0||i+1==n){auto x=r.feature();f.write((char*)x.data(),228*4);}}}else throw runtime_error("unknown mode");}
 catch(exception&e){cerr<<e.what()<<"\n";return 1;}return 0;}
