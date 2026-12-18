"""Generate a separate native rolling-ledger candidate from pinned sources.
Do not modify the incumbent. Absolute sequence ids remain monotonically increasing.
"""
from pathlib import Path
import hashlib,re,sys,os
D=Path(__file__).resolve().parent
ROOT=D.parent.parent/'runtime/triple_ledger_cumulative'
PIN={
    "parent/dual/dual_ledger.hpp": "0d054cbb2a98374649a4f891d1999eab3157fd5687349c2a2f364e176922e010",
    "parent/third_ledger/max_loss_ledger.hpp": "09a3e65ccf78516b7a30631c3d4f7bec5ed92cc408308580b2116482085b67f3",
    "parent/dual/specialist.hpp": "0f2a638efc9f7b1fa1a065fa949db4cd06b7792d0ce2606621b8e2e9790afd26",
    "cooperative_learning.hpp": "9fc134e6c5457002561dda9da6f8a81eced68ac6fb96d210b5ac8c458f7d250d",
    "parent/advanced_sources/advanced_sources.hpp": "94d7a932d8960bae33cfae8e7e218ed10711bb2ffe88adda703a9ef7501ddb0f",
    "parent/route_connection/route_connection.hpp": "9acdc291f840e1b3329a5d7f410ee121883ff3df321499b9701690830ca3dd8c",
    "parent/advanced_sources/training_evidence.hpp": "c19384a2ce8694e8a6c77251eac24b8643e379bd2eed35a564dbbb6ede89eb3c",
    "engine_aovl.cpp": "aa66d0de1aff3ed80de8d5fc65b666236025de48a6d1d1014eb695ddf6d8d5c0"
}
def one(s,a,b):
    if s.count(a)!=1:raise RuntimeError('source hook '+a[:90]+' count '+str(s.count(a)))
    return s.replace(a,b,1)
RING='''// Absolute ordinal of a row is stable; expired payload is destroyed.
template<class T> class WindowRows {
 std::deque<T> rows; size_t base_=0;
public:
 size_t first() const{return base_;}
 size_t size() const{return base_+rows.size();}
 size_t resident()const{return rows.size();}
 void drop(){if(rows.empty())throw std::logic_error("empty rolling storage");rows.pop_front();++base_;}
 void push_back(const T& x){rows.push_back(x);}
 T& at(size_t i){if(i<base_||i>=size())throw std::out_of_range("expired ledger row");return rows[i-base_];}
 const T& at(size_t i)const{if(i<base_||i>=size())throw std::out_of_range("expired ledger row");return rows[i-base_];}
 T& operator[](size_t i){return at(i);}
 const T& operator[](size_t i)const{return at(i);}
};
inline constexpr int64_t ledger_window_ms=120000;
'''
def dual(s):
    s=one(s,'struct Ledger {',RING+'struct Ledger {')
    s=one(s,'std::vector<Actual> actual;std::vector<Virtual> perfect;','WindowRows<Actual> actual;WindowRows<Virtual> perfect;')
    s=one(s,' size_t size()const{return actual.size();}', ''' size_t size()const{return actual.size();}
 size_t live_first()const{size_t i=actual.first();while(i<size()&&last_ms-actual[i].ms>ledger_window_ms)++i;return i;}
 size_t live_count()const{return size()-live_first();}
 size_t max_resident=0;
 // Open orders are execution obligations, never historical forecast inputs.
 // At a market gap, the open anchor is retained solely until settlement.
 void expire(){
  while(actual.first()<actual.size()){
   size_t i=actual.first();const auto&a=actual[i];const auto&v=perfect[i];
   if(last_ms-a.ms<=ledger_window_ms||a.settle<0||v.mature<0||a.settle>=last||v.mature>=last)break;
   by_id[a.id]=-1;actual.drop();perfect.drop();
  }
 }
''')
    s=one(s,'   ++it;\n  }\n }','   ++it;\n  }\n  expire();\n }')
    s=one(s,'max_pending=std::max(max_pending,int64_t(pending.size()));','max_pending=std::max(max_pending,int64_t(pending.size()));max_resident=std::max(max_resident,actual.resident());')
    # Preserve every clock column, while applying hard cap to its source data.
    s=one(s,'i>0;){--i;const auto&a=actual[i];','i>live_first();){--i;const auto&a=actual[i];')
    s=one(s,'if(age>clocks.back()&&ordage>events.back())break;', 'if(age>ledger_window_ms)break;')
    return s
def loss(s):
    s=one(s,' using hg41::Ledger::size;', ''' using hg41::Ledger::size;
 using hg41::Ledger::live_first;
 using hg41::Ledger::live_count;
 using hg41::Ledger::max_resident;''')
    return one(s,'   ++it;\n  }\n }','   ++it;\n  }\n  expire();\n }')
def consumers(rel,s):
    if rel.endswith('specialist.hpp'):
        if s.count('books.actual.size();i>0;')!=2:raise RuntimeError('specialist scans')
        return s.replace('books.actual.size();i>0;','books.actual.size();i>books.live_first();')
    if rel.endswith('cooperative_learning.hpp'):
        s=one(s,'dual.size();i>0;','dual.size();i>dual.live_first();')
        return one(s,'if(age>hg41::clocks.back()&&ord>hg41::events.back())break;','if(age>hg41::ledger_window_ms)break;')
    if rel.endswith('training_evidence.hpp'):
        return one(s,'if(i>=d.size()||i>=l.size())return false;', 'if(i<d.live_first()||i<l.live_first()||i>=d.size()||i>=l.size())return false;')
    return one(s,'dual.size();i>0;','dual.size();i>dual.live_first();')
def engine(s):
    s=one(s,'for(size_t i=size_t(first);i<r.dl41.size()&&out<capacity;++i)', 'for(size_t i=std::max(size_t(first),r.dl41.live_first());i<r.dl41.size()&&out<capacity;++i)')
    # Historical full raw book exports explicitly fail closed once any row expires.
    # Actual cash reporting is the independent native BaselineTrade settlement journal.
    s=one(s,'if(size_t(n)!=a.dl41.size())return 0;', 'if(size_t(n)!=a.dl41.size()||a.dl41.live_first()!=0)return 0;')
    s=one(s,'if(n!=int(r.loss_book.size()))return 0;for(int i=0;i<n;i++){auto v=r.loss_book.signed_row(i);','if(n!=int(r.loss_book.size())||r.loss_book.live_first()!=0)return 0;for(int i=0;i<n;i++){auto v=r.loss_book.signed_row(i);')
    # All legacy extended exports are diagnostic-only, reject expired reads.
    s=s.replace('if(n!=int(r.dl41.perfect.size()))return 0;','if(n!=int(r.dl41.perfect.size())||r.dl41.live_first()!=0)return 0;')
    s=s.replace('if(n!=int(r.loss_book.size()))return 0;','if(n!=int(r.loss_book.size())||r.loss_book.live_first()!=0)return 0;')
    # Existing entry/settlement count stays absolute; expose bounded live rows.
    s+='''\nextern "C" int hg_roll_first(void*p){if(!p)return -1;auto&r=*static_cast<ReplayState*>(p);return r.dl41.live_first()==r.loss_book.live_first()?int(r.dl41.live_first()):-1;}
extern "C" int hg_roll_count(void*p){if(!p)return -1;auto&r=*static_cast<ReplayState*>(p);return r.dl41.live_count()==r.loss_book.live_count()?int(r.dl41.live_count()):-1;}
extern "C" int hg_roll_read(void*p,int64_t*a,int64_t*b,int n){if(!p||n<0||(!a&&n)||(!b&&n))return 0;auto&r=*static_cast<ReplayState*>(p);if(n!=hg_roll_count(p))return 0;size_t j=r.dl41.live_first();for(int i=0;i<n;++i){auto u=r.dl41.row_at(j+i);auto v=r.loss_book.signed_row(j+i);std::copy(u.begin(),u.end(),a+23LL*i);std::copy(v.begin(),v.end(),b+23LL*i);}return 1;}
extern "C" int hg_roll_stats(void*p,int64_t*out){if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);out[0]=r.dl41.size();out[1]=r.dl41.live_count();out[2]=r.dl41.actual.resident();out[3]=r.dl41.max_resident;out[4]=r.loss_book.live_count();out[5]=r.loss_book.max_resident;out[6]=r.dl41.live_first();return 1;}
'''
    return s
PATCHES={'parent/dual/dual_ledger.hpp':dual,'parent/third_ledger/max_loss_ledger.hpp':loss,'parent/dual/specialist.hpp':None,'cooperative_learning.hpp':None,'parent/advanced_sources/advanced_sources.hpp':None,'parent/route_connection/route_connection.hpp':None,'parent/advanced_sources/training_evidence.hpp':None,'engine_aovl.cpp':engine}
def generate(out):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    for rel,fn in PATCHES.items():
        src=ROOT/rel
        if rel in PIN and hashlib.sha256(src.read_bytes()).hexdigest()!=PIN[rel]:raise RuntimeError('source pin '+rel)
        s=src.read_text();dst=out/rel;dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.is_symlink():dst.unlink()
        dst.write_text(fn(s) if fn else consumers(rel,s))
if __name__=='__main__':generate(sys.argv[1])
