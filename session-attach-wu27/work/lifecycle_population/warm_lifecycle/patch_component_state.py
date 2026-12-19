"""Add field-wise recovery surfaces, without changing any inference logic."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def patch(rel, replacements):
    p=root/rel;s=p.read_text()
    for old,new in replacements:
        if s.count(old)!=1:raise RuntimeError((rel,old,s.count(old)))
        s=s.replace(old,new,1)
    if p.is_symlink():p.unlink()
    p.write_text(s)
patch('parent/dual/dual_ledger.hpp',[
(' size_t first() const{return base_;}', ''' template<class A> void wu27_state(A& a){
  a(base_,rows);
  if(base_>a.max_slots||rows.size()>a.max_slots-base_)throw std::runtime_error("window ordinal bound");
 }
 size_t first() const{return base_;}'''),
(' size_t size()const{return capacity;}', ''' template<class A> void wu27_state(A& a){
  a(capacity,frontier,payload,order);
  if(capacity>a.max_slots||payload.size()!=order.size())throw std::runtime_error("timed slot bound");
  int64_t prior=-1;std::set<size_t> keys;
  for(const auto& e:order){
   if(e.first<prior||e.first>frontier||frontier-e.first>ledger_window_ms||e.second>=capacity||!payload.count(e.second)||!keys.insert(e.second).second)throw std::runtime_error("invalid timed slot event");
   prior=e.first;
  }
 }
 size_t size()const{return capacity;}'''),
(' size_t max_resident=0;', ''' size_t max_resident=0;
 template<class A> void wu27_state(A& a){
  size_t cap=by_id.size();
  a(cap,actual,perfect,pending,last,last_ms,enabled,quote_count,max_pending,max_resident);
  if(cap>a.max_slots||actual.first()!=perfect.first()||actual.size()!=perfect.size()||actual.resident()>max_resident||pending.size()>size_t(max_pending))throw std::runtime_error("invalid ledger state");
  if constexpr(A::reading)by_id.assign(cap,-1);
  std::set<size_t> keys;
  int64_t prior=-1;
  for(size_t i=actual.first();i<actual.size();++i){
   const auto& x=actual[i];const auto& y=perfect[i];
   if(x.id<0||size_t(x.id)>=cap||x.id!=y.id||x.fill!=y.fill||x.ms!=y.ms||x.units!=y.units||x.bid!=y.bid||x.ask!=y.ask||x.fill>last||x.ms>last_ms||x.ms<prior||x.side<0||x.side>1||x.units<1||x.settle>last||y.mature>last||!keys.insert(size_t(x.id)).second)throw std::runtime_error("invalid ledger anchor");
   if constexpr(A::reading)by_id[x.id]=int64_t(i);
   else if(by_id[x.id]!=int64_t(i))throw std::runtime_error("ledger index mismatch");
   prior=x.ms;
  }
  size_t prior_pending=0;bool first=true;
  for(size_t i:pending){if(i<actual.first()||i>=actual.size()||(!first&&i<=prior_pending)||perfect[i].mature>=0)throw std::runtime_error("invalid pending virtual");prior_pending=i;first=false;}
 }'''),
('#include <map>','#include <map>\n#include <set>')])
patch('parent/third_ledger/max_loss_ledger.hpp', [(' using hg41::Ledger::init;', ''' template<class A> void wu27_state(A& a){hg41::Ledger::wu27_state(a);}
 using hg41::Ledger::init;''')])
patch('aovl_native.hpp', [('public:\n', '''public:
 // Rolling source record state only. Frozen callbacks, projected matrices and
 // source frames are deliberately separate recovery components.
 struct WU27Rolling {hg41::WindowRows<Record> records;std::set<size_t> pending;size_t seen=0;int64_t received=-1,source_received=-1;
  template<class A> void wu27_state(A&a){a(records,pending,seen,received,source_received);for(size_t k:pending)if(k<records.first()||k>=records.size())throw std::runtime_error("invalid AOVL pending record");}
 };
 WU27Rolling wu27_capture()const{return {records,pending,seen,received,source_received};}
 void wu27_restore(WU27Rolling&& s){records=std::move(s.records);pending=std::move(s.pending);seen=s.seen;received=s.received;source_received=s.source_received;}
''')])
patch('cooperative_learning.hpp',[('public:\n    // Source-only forecasts', '''public:
 struct WU27Student {int book=-1;std::array<Relationship,2> teacher;Signals published{};template<class A> void wu27_state(A&a){a(book,teacher,published);}};
 struct WU27Cooperation {
  hg41::TimedSlots<ContextRecord> contexts;std::array<WU27Student,B> students;
  int64_t frontier=-1,now=-1,processed=0;int opportunity=-1,range05_published=0,range05_matured=0;bool active=false;
  hgaovl::Connection::WU27Rolling source;
  template<class A> void wu27_state(A&a){a(contexts,students,frontier,now,processed,opportunity,range05_published,range05_matured,active,source);if(range05_matured>range05_published)throw std::runtime_error("invalid source progress");if(active)for(int i=0;i<B;i++)if(students[i].book!=i)throw std::runtime_error("invalid recipient book");}
 };
 WU27Cooperation wu27_capture()const{
  WU27Cooperation s;s.contexts=contexts;
  for(int i=0;i<B;i++){s.students[i].book=students[i].book;s.students[i].teacher=students[i].teacher;s.students[i].published=students[i].published;}
  s.frontier=frontier;s.now=now;s.processed=processed;s.opportunity=opportunity;s.range05_published=range05_published;s.range05_matured=range05_matured;s.active=active_;s.source=source_aovl.wu27_capture();return s;
 }
 void wu27_restore(WU27Cooperation&& s){
  contexts=std::move(s.contexts);
  for(int i=0;i<B;i++){students[i].book=s.students[i].book;students[i].teacher=std::move(s.students[i].teacher);students[i].published=std::move(s.students[i].published);}
  frontier=s.frontier;now=s.now;processed=s.processed;opportunity=s.opportunity;range05_published=s.range05_published;range05_matured=s.range05_matured;active_=s.active;source_aovl.wu27_restore(std::move(s.source));
 }
    // Source-only forecasts''')])
