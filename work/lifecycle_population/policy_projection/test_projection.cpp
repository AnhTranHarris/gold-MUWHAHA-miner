#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <cassert>
#include <iostream>
#include <vector>
#include "native_file_spool.hpp"
#include "projection.hpp"
struct Row{int64_t dt,t;int32_t f,valid,sel,base_side,g[5];float p[12];int32_t y[2];};static_assert(sizeof(Row)==112);
struct Probe {int fill,month,id,ready;};
int main(){
 using M=tlproject::Matrix<Row,int32_t,double>;
 tlproject::Two<M> two;std::vector<Probe> probes;
 int comparisons=0;
 for(int i=0;i<180;i++){probes.push_back({i*4,i/60,i,i*4+18});if(i%7==0)probes.push_back({i*4,i/60,1000+i,i*4+18});}
 for(int d=0;d<720;d++){
  int month=d/240;
  // Exercise the same adjacent bundle at the speculative decision and the one-quote rollback.
  for(int cut: {d,d-1}){
   if(cut<0)continue;
   M&c=two.get(month);
   auto labels=[](Row&r,int32_t*paths,const Probe&p){r.valid=p.id%3!=0;r.y[0]=p.id*3;r.y[1]=-p.id;if(r.valid)for(int k=0;k<8;k++)paths[k]=p.id+k;};
   auto add_to=[&](M&c,const Probe&p,bool ready){Row r{};r.dt=p.fill-1;r.t=p.fill;r.f=p.fill;r.sel=p.id%2;r.p[0]=p.id*.1f;c.parent.push_back(p.id);c.stat.push_back(p.id*.125);c.paths.resize(c.paths.size()+8);if(ready&&p.ready<=cut)labels(r,c.paths.data()+c.paths.size()-8,p);c.rows.push_back(r);};
   auto add=[&](const Probe&p,bool ready){add_to(c,p,ready);};auto bundle=[](const Probe&p){return p.month;};
   auto refresh=[&](size_t i,const Probe&p,int t){if(p.ready>t)return false;labels(c.rows[i],c.paths.data()+8*i,p);return true;};
   tlproject::commit(c,probes,cut,add,bundle,0);tlproject::release(c,probes,cut,refresh);
   {
    tlproject::Tail<M> tail(c);tlproject::speculative_labels(c,probes,cut,tail,refresh);tlproject::speculative_rows(c,probes,cut,add,bundle);
    M ref;int last=-1;for(auto&p:probes){if(p.fill>cut)break;if(p.month!=month||p.fill==last)continue;last=p.fill;add_to(ref,p,true);}
    assert(tlproject::row_exact(c.rows,ref.rows));assert(tlproject::exact(c.parent,ref.parent));assert(tlproject::exact(c.stat,ref.stat));assert(tlproject::exact(c.paths,ref.paths));++comparisons;
   }
   for(size_t i=c.mature;i<c.rows.size();i++){assert(!c.rows[i].valid&&!c.rows[i].y[0]&&!c.rows[i].y[1]);for(int k=0;k<8;k++)assert(!c.paths[i*8+k]);}
  }
 }
 // Revisit an evicted bundle and deterministically rebuild it.
 assert(two.get(0).refs.empty());
 std::cout<<"PASS "<<comparisons<<" projection comparisons including duplicate fills, label release, one-quote reversal and three source bundles\n";
}
