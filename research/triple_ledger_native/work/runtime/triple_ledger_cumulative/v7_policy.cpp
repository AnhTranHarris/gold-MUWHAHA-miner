#define main oldmain
#include "original_v6/replay.cpp"
#undef main
constexpr int K=14, G=512;
struct Heads{float p[K];};
struct Stat2{int64_t last=0;double an[2]{},aw[2]{},au[2]{},vn[2]{},vs[2]{};void decay(int64_t t,double half){if(last&&t<last)throw runtime_error("time reversal");double k=last?exp2(-double(t-last)/half):1.;for(int s=0;s<2;s++){an[s]*=k;aw[s]*=k;au[s]*=k;vn[s]*=k;vs[s]*=k;}last=t;}};
struct Memory{array<array<Stat2,G>,2> s{};};
struct Evidence{double w[2]{},u[2]{},v[2]{};};
struct Policy7{const char*name;int type;int schedule;double th;};
const vector<Policy7> pol={{"R17_actual",1,0,0},{"R18_virtual",2,0,0},{"R19_ridge",3,0,0},{"R19_tree",4,0,0},{"R19_joint",5,0,0},{"R20_dual_memory",6,0,0},{"R20_deferral",7,0,0},{"R20_deferral_cash",8,0,0},{"R21_broad_matched",7,1,0},{"R21_broad_cash",8,1,0},{"R21_dynamic",7,2,.48723022949927636},{"R21_dynamic_broad",7,2,.418054070610155}};
array<int,7> groups(const Row&r,const Heads&h){int sig=0;for(int k=10;k<14;k++)sig=sig*2+(h.p[k]>0);int conf=min(3,int(abs(h.p[10])*12));int state=(r.g[1]-1)%9;return {r.g[0],r.g[1],r.g[2],r.g[3],r.g[4],263+state*16+sig,407+sig*4+conf};}
void learn(Memory&b,const Row&r,const Heads&h,int side,int64_t t){if(!r.valid)return;auto g=groups(r,h);int best=r.y[1]>r.y[0];bool perfect=r.y[best]>0&&r.y[0]!=r.y[1];for(int k=0;k<2;k++)for(int c:g){auto&z=b.s[k][c];z.decay(t,k?21600000.:1800000.);z.an[side]++;z.aw[side]+=(r.y[side]>0)-h.p[side];z.au[side]+=utility(r.y[side])-h.p[2+side];if(perfect){double weight=1+min(3.,abs(double(r.y[1]-r.y[0]))/100.);for(int s=0;s<2;s++){z.vn[s]+=weight;z.vs[s]+=weight*((best==s)-h.p[4+s]);}}}}
Evidence query(Memory&b,const Row&r,const Heads&h){auto g=groups(r,h);Evidence e;double den=0;for(int k=0;k<2;k++)for(int i=0;i<7;i++){auto&z=b.s[k][g[i]];z.decay(r.dt,k?21600000.:1800000.);double w=(k?.65:1.)*(i==0?.3:i==6?1.25:1.);den+=w;for(int s=0;s<2;s++){e.w[s]+=w*z.aw[s]/(z.an[s]+25);e.u[s]+=w*z.au[s]/(z.an[s]+25);e.v[s]+=w*z.vs[s]/(z.vn[s]+35);}}for(int s=0;s<2;s++){e.w[s]/=den;e.u[s]/=den;e.v[s]/=den;}return e;}
vector<Out> run(const vector<Row>&r,const vector<Heads>&h,const vector<Out>&parent,const vector<Out>&broad,const Policy7&p,Memory&b){vector<Out>o(r.size(),{-1,0,0,0});size_t j=0;int64_t slots[3]={-1,-1,-1};for(size_t i=0;i<r.size();i++){auto&z=r[i];auto&f=h[i];if(i&&z.dt<r[i-1].dt)throw runtime_error("decision order");while(j<i&&r[j].t+32000<=z.dt){if(o[j].side>=0&&p.type>=6)learn(b,r[j],h[j],o[j].side,z.dt);j++;}int ps=parent[i].side>=0?parent[i].side:f.p[10]>0;double sign=ps?1.:-1.;Evidence e;if(p.type>=6)e=query(b,z,f);double win[2],cash[2],virt[2];for(int s=0;s<2;s++){win[s]=clamp(f.p[s]+e.w[s],0.,1.);cash[s]=f.p[2+s]+e.u[s];virt[s]=clamp(f.p[4+s]+e.v[s],0.,1.);}double a=.70*(win[1]-win[0])+.30*tanh(cash[1]-cash[0]);double v=virt[1]-virt[0];double old=.55*f.p[10]+.15*(f.p[11]+f.p[12]+f.p[13]);double ridge=f.p[6]+.13*f.p[7],tree=f.p[8]+.13*f.p[9];double d=old;
 if(p.type==1)d=.4*old+.6*a;
 if(p.type==2)d=.4*old+.35*a+.25*v;
 if(p.type==3)d=-sign*(ridge-.02*abs(old));
 if(p.type==4)d=-sign*(tree-.02*abs(old));
 if(p.type==5)d=-sign*(.5*ridge+.5*tree-.02*abs(old));
 if(p.type==6)d=.30*old+.45*a+.25*v;
 if(p.type==7||p.type==8){double cw=p.type==8?.30:.10;double change=.5*(f.p[6]+f.p[8])+cw*.5*(f.p[7]+f.p[9]);double d2=.55*a+.45*v;d=-sign*(.65*change-.35*sign*d2-.03*abs(old));}
 int side=d>0;bool sel=p.schedule==0?parent[i].side>=0:broad[i].side>=0;
 if(p.schedule==2){double op=z.p[1+side]+.06*(win[side]-.8)+.025*tanh(cash[side]-cash[1-side]);sel=false;if(op>=p.th){int k=-1;for(int s=0;s<3;s++)if(slots[s]<z.dt){k=s;break;}if(k>=0){if(z.t-z.dt>2000)slots[k]=z.dt+2000;else{sel=true;slots[k]=z.t+30000;}}}}
 o[i]={sel?side:-1,float(d),float(a),float(v)};
 }return o;}
int v7_original_router_main(int argc,char**argv){if(argc<3||argc>5)return 2;string p=argv[1],o=argv[2];int months=argc>=4?stoi(argv[3]):9;size_t cap=argc>=5?stoull(argv[4]):size_t(-1);for(auto policy:pol){Memory b;for(int m=1;m<=months;m++){string ms=to_string(m);auto r=load<Row>(p+"input"+ms+".bin");auto h=load<Heads>(p+"heads"+ms+".bin");auto parent=load<Out>(p+"parent"+ms+".bin");auto broad=load<Out>(p+"broad"+ms+".bin");if(r.size()!=h.size()||r.size()!=parent.size()||r.size()!=broad.size())return 5;size_t n=min(r.size(),cap);r.resize(n);h.resize(n);parent.resize(n);broad.resize(n);auto v=run(r,h,parent,broad,policy,b);ofstream f(o+"m"+ms+"_"+policy.name+".bin",ios::binary);f.write((char*)v.data(),v.size()*sizeof(Out));if(!f)return 4;}cout<<policy.name<<" done\n"<<flush;}return 0;}

#include "source_month.hpp"
extern "C" int aovl7_policy_received(const Row*r,const Heads*h,const Heads*g,const Out*p,const Out*b,int n,float*out){try{if(!r||!h||!g||!p||!b||n<=0||!out)return 0;vector<Row>rows(r,r+n);vector<Heads>heads(h,h+n),bheads(g,g+n);vector<Out>parent(p,p+n),broad(b,b+n);int j=0;for(int k=0;k<2;k++)for(auto&policy:pol){Memory m;Out x{};size_t i=0;while(i<rows.size()){size_t j=i+1;while(j<rows.size()&&aovl_source_month(rows[j].dt)==aovl_source_month(rows[i].dt))++j;vector<Row>rr(rows.begin()+i,rows.begin()+j);const auto&hh=k?bheads:heads;const auto&pp=k?broad:parent;vector<Heads>rh(hh.begin()+i,hh.begin()+j);vector<Out>rp(pp.begin()+i,pp.begin()+j),rb(broad.begin()+i,broad.begin()+j);x=run(rr,rh,rp,rb,policy,m).back();i=j;}out[j++]=x.side;out[j++]=x.score;out[j++]=x.actual;out[j++]=x.virt;}return j==96;}catch(...){return 0;}}
