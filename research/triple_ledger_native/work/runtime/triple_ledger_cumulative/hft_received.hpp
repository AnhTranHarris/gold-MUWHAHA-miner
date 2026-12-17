#pragma once
// Read-only source lifecycle journal. Original HoldBook and HFT09 books remain
// the actual consumers of the original scoring and feedback functions.
namespace hghft {
struct Record {
 // kind 0 H7 actual, 1 H7 positive corrective, 2 H9 actual residual,
 // 3 H9 positive corrective, 4 H7 selected decision, 5 H9 selected decision.
 // Source book and selected-side identity are independent of recipient/peer book.
 std::array<int64_t,13> m{}; std::array<double,5> v{};
};
struct Journal {
 bool enabled=false; std::vector<Record> rows,pending;
 void add(int kind,int id,int f,int s,int anchor,int ac,int mark,int age,int trend,int net,int candidate,int64_t ready,int64_t source_ms,double value,double prob=0,double adj=0,double bonus=0,double score=0,bool defer=false){
  if(!enabled)return;
  Record r{{kind,id,f,s,anchor,ac,mark,age,trend,net,candidate,ready,source_ms},{value,prob,adj,bonus,score}};
  (defer?pending:rows).push_back(r);
 }
 void advance(int j){if(!enabled)return;for(auto&r:pending){if(r.m[11]!=j)throw std::logic_error("HFT pending ordinal");rows.push_back(r);}pending.clear();}
 int size()const{return int(rows.size());}
 bool read(int i,int64_t c,int frontier,int64_t*m,double*v)const{if(!enabled||i<0||size_t(i)>=rows.size()||c>=frontier||!m||!v)return false;auto&r=rows[i];if(r.m[11]>=c)return false;std::copy(r.m.begin(),r.m.end(),m);std::copy(r.v.begin(),r.v.end(),v);return true;}
};
}
