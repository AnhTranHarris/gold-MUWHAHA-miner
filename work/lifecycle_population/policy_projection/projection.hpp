#pragma once
// These are source-policy ABI projections, not book records. Retain only active
// and adjacent source bundles. Committed data is immutable except for label release.
namespace tlproject {
inline uint64_t stats[16]{};
template<class R,class Parent,class Stat> struct Matrix {
 int bundle=-1,last=-1;size_t cursor=0,mature=0;
 std::vector<R,tlspool::Allocator<R>> rows;
 std::vector<Parent,tlspool::Allocator<Parent>> parent;
 std::vector<Stat,tlspool::Allocator<Stat>> stat;
 std::vector<int32_t,tlspool::Allocator<int32_t>> paths;
 std::vector<size_t> refs;
 void clear_label(size_t i){auto&r=rows[i];r.valid=0;r.y[0]=r.y[1]=0;if(!paths.empty())std::fill_n(paths.data()+8*i,8,0);}
};
template<class M> struct Two {
 std::array<M,2> store{};int recent=0;
 M& get(int bundle){
  for(int k=0;k<2;k++)if(store[k].bundle==bundle){recent=k;return store[k];}
  int k=1-recent;store[k]=M{};store[k].bundle=bundle;recent=k;return store[k];
 }
};
template<class M> struct Tail {
 M& m;size_t n,p,s,path,release;
 Tail(M&v):m(v),n(v.rows.size()),p(v.parent.size()),s(v.stat.size()),path(v.paths.size()),release(v.mature){}
 ~Tail(){m.rows.resize(n);m.parent.resize(p);m.stat.resize(s);m.paths.resize(path);for(size_t j=m.mature;j<release;++j)m.clear_label(j);}
};
template<class V> bool exact(const V&a,const V&b){return a.size()==b.size()&&(a.empty()||!std::memcmp(a.data(),b.data(),a.size()*sizeof(typename V::value_type)));}
template<class V> bool row_exact(const V&a,const V&b){if(a.size()!=b.size())return false;for(size_t k=0;k<a.size();k++)if(std::memcmp(&a[k],&b[k],108))return false;return true;}
template<class M,class Probes,class Add,class Month>
void commit(M&c,const Probes&probes,int d,Add&&add,Month&&month,int k){
 if(c.last>d)throw std::logic_error("projection committed frontier reversal");
 for(;c.cursor<probes.size();++c.cursor){auto&p=probes[c.cursor];if(p.fill<0||p.fill>=d)break;if(p.fill==c.last||month(p)!=c.bundle)continue;
  add(p,false);c.refs.push_back(c.cursor);c.last=p.fill;++stats[4*k+1];
 }
 ++stats[4*k];stats[4*k+2]+=c.refs.size();
}
template<class M,class Probes,class Refresh>
void release(M&c,const Probes&probes,int d,Refresh&&refresh){
 while(c.mature<c.refs.size()&&refresh(c.mature,probes[c.refs[c.mature]],d-1))++c.mature;
}
template<class M,class Probes,class Refresh>
void speculative_labels(M&c,const Probes&probes,int d,Tail<M>&tail,Refresh&&refresh){
 for(size_t j=c.mature;j<c.refs.size();++j){if(!refresh(j,probes[c.refs[j]],d))break;tail.release=j+1;}
}
template<class M,class Probes,class Add,class Month>
void speculative_rows(M&c,const Probes&probes,int d,Add&&add,Month&&month){
 int last=c.last;
 for(size_t i=c.cursor;i<probes.size();++i){auto&p=probes[i];if(p.fill<0||p.fill>d)break;if(p.fill==last||month(p)!=c.bundle)continue;last=p.fill;add(p,true);}
}
}
