"""Bound the native decision-side book/peer contexts without changing the inherited heads.
Capacity/ordinal ABI remains unchanged; expired rows are physically erased."""
from pathlib import Path
import sys,hashlib
PIN={'aovl_native.hpp': '86ba3690a67b3be4bf56d55bf367ed4440a0a1542861534479e272f5036bbd78', 'v16_received.hpp': '194a2f9a34d4dce39fb93e782eefeee0c994c114b7aa086b5f21378c981cf41d'}
P=Path(sys.argv[1])
def edit(rel,fn):
 p=P/rel
 if rel in PIN and hashlib.sha256(p.read_bytes()).hexdigest()!=PIN[rel]:raise ValueError("source pin "+rel)
 s=p.read_text();out=fn(s)
 if p.is_symlink():p.unlink()
 p.write_text(out)
def one(s,a,b):
 if s.count(a)!=1:raise ValueError((a,s.count(a)))
 return s.replace(a,b,1)
def header(s):
 s="#include <map>\n"+s
 return one(s,'inline constexpr int64_t ledger_window_ms=120000;', '''inline constexpr int64_t ledger_window_ms=120000;
template<class T> class TimedSlots {
 std::map<size_t,T> payload; std::deque<std::pair<int64_t,size_t>> order;
 size_t capacity=0; int64_t frontier=-1;
public:
 size_t size()const{return capacity;}
 size_t resident()const{return payload.size();}
 bool contains(size_t k)const{return payload.find(k)!=payload.end();}
 void resize(size_t n){if(n<capacity)throw std::logic_error("timed slot shrink");capacity=n;}
 void expire(int64_t t){if(t<frontier)throw std::logic_error("timed slot reversal");frontier=t;while(!order.empty()&&t-order.front().first>ledger_window_ms){payload.erase(order.front().second);order.pop_front();}}
 T& open(size_t k,int64_t t){expire(t);if(k>=capacity||contains(k))throw std::logic_error("timed slot duplicate or capacity");order.emplace_back(t,k);return payload.try_emplace(k).first->second;}
 T& at(size_t k){return payload.at(k);} const T& at(size_t k)const{return payload.at(k);}
 T& operator[](size_t k){return at(k);} const T& operator[](size_t k)const{return at(k);}
};''')
def specialist(s):
 s=one(s,'vector<Context> records;','hg41::TimedSlots<Context> records;')
 s=one(s,'auto& c=records[k];','auto& c=records.open(k,now);')
 return one(s,'size_t(a.id/2)>=records.size()','!records.contains(size_t(a.id/2))')
def cooperative(s):
 s=one(s,'std::vector<ContextRecord> contexts;','hg41::TimedSlots<ContextRecord> contexts;')
 s=one(s,'auto& cur=contexts[k];','auto& cur=contexts.open(k,t);')
 s=one(s,'const auto& c=contexts[k];if(c.ordinal','if(!contexts.contains(k))return nullptr;const auto& c=contexts[k];if(c.ordinal')
 s=one(s,'old>=contexts.size()||contexts[old]','!contexts.contains(old)||contexts[old]')
 return one(s,'int64_t decisions()const{return processed;}','void expire_book_context(int64_t t){if(active_)contexts.expire(t);}\n    size_t resident_book_context()const{return contexts.resident();}\n    int64_t decisions()const{return processed;}')
def route(s):
 s=one(s,'std::vector<Record> records;','hg41::TimedSlots<Record> records;')
 s=one(s,'auto& cur=records[k];','auto& cur=records.open(k,t);')
 s=one(s,'old>=records.size()||records[old]','!records.contains(old)||records[old]')
 return one(s,'size_t decisions()const{return processed;}','void expire_book_context(int64_t t){if(active_)records.expire(t);}\n size_t resident_book_context()const{return records.resident();}\n size_t decisions()const{return processed;}')
def advanced(s):
 s=one(s,'std::vector<Frame> frames;std::vector<Targets> targets;','hg41::TimedSlots<Frame> frames;hg41::TimedSlots<Targets> targets;')
 s=one(s,'std::any_of(frames.begin(),frames.end(),[](const Frame&f){return f.decision>=0;})','frames.resident()!=0')
 s=one(s,'auto& f=frames[k];','auto& f=frames.open(k,dt);targets.open(k,dt);')
 s=s.replace('row>=frames.size()||frames[row]','!frames.contains(row)||frames[row]').replace('old>=frames.size()||frames[old]','!frames.contains(old)||frames[old]')
 # Explicitly expire at each received market quote, but the next decision is the PREVIOUS quote.
 # Expiry is driven by decision time in native publish (same as other context stores).
 return one(s,'bool enabled()const{return active;}','bool enabled()const{return active;}\n void expire_book_context(int64_t t){if(active){frames.expire(t);targets.expire(t);}}\n size_t resident_book_context()const{return frames.resident();}')
def aovl(s):
 s=one(s,'std::vector<Record> records;std::set<size_t> pending;','hg41::WindowRows<Record> records;std::set<size_t> pending;')
 s=one(s,'if(!r3||k>=records.size()||c>received','if(!r3||k<records.first()||k>=records.size()||c>received')
 # Raw AOVL anchor rows replicate actual and virtual outcomes, not model parameters.
 a='advance_sources(q,j,students);received=j;'
 b=a+"""
 if(records.first()<dual.actual.first()){
  while(records.first()<dual.actual.first()){
   if(pending.count(records.first()))throw std::logic_error("expired unresolved AOVL anchor");
   records.drop();
  }
  auto trim=[&](auto&v){v.erase(std::remove_if(v.begin(),v.end(),[&](auto k){return size_t(k)<records.first();}),v.end());};
  for(auto&student:students)for(auto&lane:student.aovl_source.sides){trim(lane.own);for(auto&by_book:lane.incoming)for(auto&by_side:by_book)trim(by_side);}
 }
 """
 s=one(s,a,b)
 return one(s,'size_t count()const{return records.size();}','size_t resident_book_context()const{return records.resident();}size_t count()const{return records.size();}')
def v16_native(s):
 # Preserve the original native 125-second teacher/pending obligations.
 a='if(qmonth.size()<2)return;Record r;'
 b="""for(auto it=rows.begin();it!=rows.end()&&q[j].t-it->second.dt>120000;){if(it->second.counter<0||pending.count(it->first)){++it;continue;}it=rows.erase(it);}
 if(qmonth.size()<2)return;Record r;"""
 s=one(s,a,b)
 s=one(s,'auto&r=rows.at((maturity?own:inputs)[k]);','auto it=rows.find((maturity?own:inputs)[k]);if(it==rows.end())return false;const auto&r=it->second;')
 return s
edit('parent/dual/dual_ledger.hpp',header)
edit('parent/dual/specialist.hpp',specialist)
edit('cooperative_learning.hpp',cooperative)
edit('parent/route_connection/route_connection.hpp',route)
edit('parent/advanced_sources/advanced_sources.hpp',advanced)
edit('aovl_native.hpp',aovl)
edit('v16_received.hpp',v16_native)
# Counts are diagnostics, not an extra trading model. Expire on decision clock.
def engine(s):
 s=one(s,'int64_t now=q[j].t;range05.receive(q,j);','int64_t now=q[j].t;sp43.records.expire(now);loss_specialist.records.expire(now);dual_on_loss.records.expire(now);loss_on_dual.records.expire(now);reciprocal.expire_book_context(now);routes.expire_book_context(now);advanced.expire_book_context(now);range05.receive(q,j);')
 return s+'''
extern "C" int hg_roll_derived(void*p,int64_t*out){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);out[0]=r.sp43.records.resident()+r.loss_specialist.records.resident()+r.dual_on_loss.records.resident()+r.loss_on_dual.records.resident();out[1]=r.reciprocal.resident_book_context();out[2]=r.routes.resident_book_context();out[3]=r.advanced.resident_book_context();out[4]=r.reciprocal.aovl().resident_book_context();return 1;}
'''
edit('engine_aovl.cpp',engine)
