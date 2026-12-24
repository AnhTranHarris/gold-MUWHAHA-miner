"""Generate a rolling ledger implementation from the protected source.
Only replace storage, bounds, receiving cursors and report access; no model changes."""
from pathlib import Path
import sys, shutil
R=Path(sys.argv[1]); O=Path(sys.argv[2]); O.mkdir(parents=True,exist_ok=True)
H=Path(__file__).resolve().parent
def edit(rel,fn):
 p=R/rel;s=p.read_text();q=O/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_text(fn(s))
def put(s,a,b):
 assert a in s,a
 return s.replace(a,b)
def dual(s):
 s=put(s,'#include "persistence.hpp"','#include "persistence.hpp"\n#include "rolling_storage.hpp"')
 s=put(s,'std::vector<Actual> actual;std::vector<Virtual> perfect;','tl_rolling::Book<Actual> actual;tl_rolling::Book<Virtual> perfect;')
 s=put(s,'std::vector<int64_t> by_id;','tl_rolling::Ids by_id;')
 s=put(s,' size_t size()const{return actual.size();}', '''private:
 struct Archived {Actual a;Virtual v;};
 tl_rolling::Audit<Archived> report;
 // Only open broker positions can have a late settlement after eviction.
 std::unordered_map<int64_t,size_t> awaiting_settlement;
 std::unordered_map<int64_t,Actual> live_late_settlement;
 int64_t highest_fill_id=-1;
public:
 size_t first_index()const{return actual.first_index();}
 size_t resident()const{return actual.resident();}
 size_t size()const{return actual.size();}
 size_t evicted()const{return report.size();}
 int64_t peak_resident=0;
 void expire(int64_t t){
  while(resident()&&tl_rolling::expired(t,actual[first_index()].ms,last,actual[first_index()].fill)){
   const size_t i=first_index();const auto&a=actual[i];
   if(a.settle<0){if(report.retaining())awaiting_settlement.emplace(a.id,i);else live_late_settlement.emplace(a.id,a);}
   report.append({a,perfect[i]});by_id.erase(a.id);actual.pop_front();perfect.pop_front();
  }
  while(!pending.empty()&&pending.front()<first_index())pending.pop_front();
 }
 Virtual audit_virtual_at(size_t i)const{return i<first_index()?report.read(i).v:perfect.at(i);}
 Row audit_row_at(size_t i)const{if(i>=first_index())return row_at(i);auto z=report.read(i);return joined(z.a,z.v);}
''')
 s=put(s,'Row row_at(size_t i)const{const auto&a=actual.at(i);const auto&v=perfect.at(i);','Row row_at(size_t i)const{return joined(actual.at(i),perfect.at(i));}\n static Row joined(const Actual&a,const Virtual&v){')
 s=put(s,'   ++it;\n  }\n }','   ++it;\n  }\n  expire(t);\n }')
 s=put(s,'by_id[id]=actual.size();','if(id<=highest_fill_id||awaiting_settlement.count(id)||live_late_settlement.count(id))throw std::logic_error("duplicate/nonmonotone order");highest_fill_id=id;by_id[id]=actual.size();')
 s=put(s,'max_pending=std::max(max_pending,int64_t(pending.size()));','max_pending=std::max(max_pending,int64_t(pending.size()));peak_resident=std::max(peak_resident,int64_t(resident()));')
 s=put(s,'||by_id[id]<0||j!=last','||j!=last')
 s=put(s,'  auto&a=actual[by_id[id]];if(a.settle>=0||j<=a.fill)throw std::logic_error("duplicate/early settlement");a.settle=j;a.settle_ms=t;a.unit_cash=net;a.total_cash=net*a.units;', '''  auto settle_row=[&](Actual&a){if(a.settle>=0||j<=a.fill)throw std::logic_error("duplicate/early settlement");a.settle=j;a.settle_ms=t;a.unit_cash=net;a.total_cash=net*a.units;};
  int64_t i=by_id[id];if(i>=0){settle_row(actual[size_t(i)]);return;}
  if(!report.retaining()){auto it=live_late_settlement.find(id);if(it==live_late_settlement.end())throw std::logic_error("unknown late operational settlement");settle_row(it->second);live_late_settlement.erase(it);return;}
  auto it=awaiting_settlement.find(id);if(it==awaiting_settlement.end())throw std::logic_error("unknown expired settlement");
  auto z=report.read(it->second);settle_row(z.a);report.patch(it->second,z);awaiting_settlement.erase(it);''')
 s=put(s,'for(size_t i=actual.size();i>0;)','for(size_t i=actual.size();i>actual.first_index();)')
 s=put(s,'if(age>clocks.back()&&ordage>events.back())break;','if(age>tl_rolling::ttl||ordage>=tl_rolling::quote_limit)break;')
 return s
def loss(s):
 s=put(s,' using hg41::Ledger::size;',' using hg41::Ledger::size;\n using hg41::Ledger::first_index;\n using hg41::Ledger::resident;\n using hg41::Ledger::peak_resident;\n using hg41::Ledger::evicted;\n using hg41::Ledger::audit_virtual_at;')
 s=put(s,'auto z=hg41::Ledger::row_at(i);','return signed_values(hg41::Ledger::row_at(i));\n }\n hg41::Row audit_signed_row(size_t i)const{return signed_values(hg41::Ledger::audit_row_at(i));}\n static hg41::Row signed_values(hg41::Row z){')
 return put(s,'   ++it;\n  }\n }','   ++it;\n  }\n  expire(t);\n }')
edit('parent/dual/dual_ledger.hpp',dual);edit('parent/third_ledger/max_loss_ledger.hpp',loss)
for rel,expr in [('parent/dual/specialist.hpp','books.actual'),('cooperative_learning.hpp','dual'),('parent/advanced_sources/advanced_sources.hpp','dual'),('parent/route_connection/route_connection.hpp','dual')]:
 edit(rel,lambda s,e=expr:put(s,f'for(size_t i={e}.size();i>0;)',f'for(size_t i={e}.size();i>{e}.first_index();)'))
edit('parent/advanced_sources/training_evidence.hpp',lambda s:put(s,'if(i>=d.size()||i>=l.size())','if(i<d.first_index()||i<l.first_index()||i>=d.size()||i>=l.size())'))
for rel in ['e07_received.hpp','addenda/advanced_sources/advisers/received_lifecycle_connection_20261210/received_runtime.hpp']:
 edit(rel,lambda s:put(s,'while(cursor<book.actual.size())','cursor=std::max(cursor,book.first_index());while(cursor<book.actual.size())'))
# Apply after event policy generation; keep frozen math intact.
def aovl(s):
 s=put(s,'std::vector<Record> records;std::set<size_t> pending;', 'tl_rolling::Book<Record> records;tl_rolling::Audit<Record> record_report;std::set<size_t> pending;')
 s=put(s,'size_t k=*it;auto&z=records[k];const auto&a=dual.actual[k];','size_t k=*it;if(k<dual.first_index()){it=pending.erase(it);continue;}auto&z=records[k];const auto&a=dual.actual[k];')
 # Evict each shared economic record once. Recipient lists store only IDs,
 # and are compacted only on expiry, not each quote or specialist request.
 s=put(s,'advance_sources(q,j,students);received=j;', '''advance_sources(q,j,students);received=j;
 const size_t prior_first=records.first_index();
 while(records.first_index()<dual.first_index()){
   record_report.append(records[records.first_index()]);records.pop_front();
 }
 if(prior_first!=records.first_index()){
   auto prune=[&](auto&v){v.erase(std::remove_if(v.begin(),v.end(),[&](auto i){return size_t(i)<records.first_index();}),v.end());};
   for(auto&student:students)for(auto&side:student.aovl_source.sides){prune(side.own);for(auto&book:side.incoming)for(auto&v:book)prune(v);}
 }
''')
 s=put(s,'if(!r3||k>=records.size()','if(!r3||k<records.first_index()||k>=records.size()')
 s=put(s,'const Record& record(size_t k)const{return records.at(k);}', '''const Record& record(size_t k)const{return records.at(k);}
 Record report_record(size_t k)const{return k<records.first_index()?record_report.read(k):records.at(k);}
 size_t resident_records()const{return records.resident();}''')
 return s

if (R/'aovl_native.hpp').exists():edit('aovl_native.hpp',aovl)
def engine(s):
 lines=[]
 for line in s.splitlines(keepends=True):
  if any(line.startswith('extern "C" int '+f+'(') for f in ('dl41_read','ml_read','sp46_read_early','sp49_read_persistence','sp49_read_executable','ml_early','ml_persistence','ml_executable')):
   # Archive reads only AFTER execution; report ABI unchanged.
   line=line.replace('if(size_t(n)!=a.dl41.size())','if(!a.finalized||size_t(n)!=a.dl41.size())').replace('if(n!=int(r.','if(!r.finalized||n!=int(r.')
   line=line.replace('.dl41.row_at(i)','.dl41.audit_row_at(i)').replace('.loss_book.signed_row(i)','.loss_book.audit_signed_row(i)').replace('.dl41.perfect[i]','.dl41.audit_virtual_at(i)').replace('.loss_book.virtual_at(i)','.loss_book.audit_virtual_at(i)')
  lines.append(line)
 s=''.join(lines)
 s=put(s,'const auto&z=a.reciprocal.aovl().record(i);','const auto z=a.finalized?a.reciprocal.aovl().report_record(i):a.reciprocal.aovl().record(i);')
 s=put(s,'for(size_t i=size_t(first);i<r.dl41.size()&&out<capacity;++i){','for(size_t i=std::max(size_t(first),r.dl41.first_index());i<r.dl41.size()&&out<capacity;++i){')
 s=put(s,'  if(a.fill>=d||cutoff<=a.ms+32000)break;','  if(tl_rolling::expired(now,a.ms,d,a.fill))continue;\n  if(a.fill>=d||cutoff<=a.ms+32000)break;')
 s+='''\nextern "C" int64_t dl41_first_active(void*p){return p?static_cast<ReplayState*>(p)->dl41.first_index():-1;}
extern "C" int64_t hg_rolling_book_stat(void*p,int k){if(!p)return -1;auto&r=*static_cast<ReplayState*>(p);switch(k){case 0:return r.dl41.resident();case 1:return r.loss_book.resident();case 2:return r.dl41.evicted();case 3:return r.loss_book.evicted();case 4:return r.dl41.peak_resident;case 5:return r.loss_book.peak_resident;case 6:return r.dl41.by_id.resident();case 7:return r.reciprocal.aovl().resident_records();default:return -1;}}
'''
 return s
edit('engine_aovl.cpp',engine)
edit('add_h06r4w_memory_engine.py',lambda s:put(s,'size_t i=h06r4w_pending.front();const auto&a=dl41.actual.at(i);','size_t i=h06r4w_pending.front();if(i<dl41.first_index()){h06r4w_pending.pop_front();continue;}const auto&a=dl41.actual.at(i);'))
edit('r99_live_book_port.py',lambda s:put(put(s,'        if n==self._snapshot_cursor or d==0:return self._snapshot_records','''        first=getattr(self.engine,'dl41_first_active',None)
        if first is not None:
            first.argtypes=[C.c_void_p];first.restype=C.c_int64
            self._snapshot_cursor=max(self._snapshot_cursor,first(self.handle))
            self._snapshot_records[:]=[r for r in self._snapshot_records if now-int(self._times[r['fill']])<=120000 and d-int(r['fill'])<1200]
        if n==self._snapshot_cursor or d==0:return self._snapshot_records'''),'                if f>=d:break','                if f>=d:break'))
shutil.copy2(H/'rolling_storage.hpp',O/'parent/dual/rolling_storage.hpp')
