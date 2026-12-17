#define main replay_main
#include "replay.cpp"
#undef main
struct Q{int64_t t;int32_t b,a;};static_assert(sizeof(Q)==16);
struct Peak{int32_t f,exit[2],value[2],valid;};static_assert(sizeof(Peak)==24);
int main(int argc,char**argv){if(argc!=5)return 2;auto r=load<Row>(argv[1]);auto s=load<Out>(argv[2]);auto q=load<Q>(argv[3]);if(r.size()!=s.size())return 3;ofstream out(argv[4],ios::binary);size_t checked=0;for(size_t i=0;i<r.size();i++){if(s[i].side<0)continue;auto z=r[i];int f=z.f;if(f<1||f>=int(q.size())||q[f].t!=z.t||q[f-1].t!=z.dt)throw runtime_error("entry alignment");Peak p{f,{-1,-1},{-100000,-100000},0};int k=f+1;int64_t gap=0;for(;k<int(q.size())&&q[k].t<=q[f].t+30000;k++){gap=max(gap,q[k].t-q[k-1].t);int x[]={q[k].b-q[f].a-2,q[f].b-q[k].a-2};for(int a=0;a<2;a++)if(x[a]>p.value[a]){p.value[a]=x[a];p.exit[a]=k;}}if(k<int(q.size())){gap=max(gap,q[k].t-q[k-1].t);p.valid=gap<=2000&&k>f+1;}if(p.valid!=z.valid|| (p.valid&&(p.value[0]!=z.y[0]||p.value[1]!=z.y[1])))throw runtime_error("peak mismatch");checked++;out.write((char*)&p,sizeof(p));}cout<<checked<<" exact selected paths checked\n";return !out;}
