"""Bound paired-only decision packets and context; preserve legacy research ABI."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def change(s,a,b):
    if s.count(a)!=1: raise RuntimeError((a,s.count(a)))
    return s.replace(a,b)
p=root/'cooperative_learning.hpp';s=p.read_text()
s=change(s,'std::vector<ContextRecord> contexts;', '''std::vector<ContextRecord> contexts;
    // Paired trading lanes only: the original research ABI still retains full
    // diagnostic contexts. Decision identities do not change on eviction.
    std::deque<ContextRecord> rolling_context;
    size_t context_first=0, context_limit=0, context_peak=0;
    bool bounded_context=false;
    size_t context_size() const {return bounded_context?context_limit:contexts.size();}
    bool context_present(size_t k)const{return bounded_context?k>=context_first&&k-context_first<rolling_context.size():k<contexts.size();}
    ContextRecord& context_at(size_t k){return bounded_context?rolling_context.at(k-context_first):contexts.at(k);}
    const ContextRecord& context_at(size_t k)const{return bounded_context?rolling_context.at(k-context_first):contexts.at(k);}
public:
    // A fill may arrive at most 2s after its decision. Retain the associated
    // teacher until the original fill-age 120s ledger authority has expired.
    void expire_context(int64_t t){
        if(!bounded_context)return;
        while(!rolling_context.empty() && t-rolling_context.front().time>122000){
            rolling_context.pop_front();++context_first;
        }
    }
    size_t context_resident()const{return bounded_context?rolling_context.size():contexts.size();}
    size_t context_high_water()const{return context_peak;}
    void reserve_pair_ids(size_t n){if(!bounded_context||n<context_limit)throw std::logic_error("invalid paired identity growth");context_limit=n;}
private:''')
s=change(s,'void init(size_t n){','void init(size_t n,bool bounded=false){')
s=change(s,'        contexts.resize(n);','        bounded_context=bounded;context_limit=n;if(!bounded)contexts.resize(n);')
s=change(s,'void grow_forward(size_t n){if(!active_||n<contexts.size())throw std::logic_error("forward context growth");contexts.resize(n);source_aovl.grow_forward_frames(n);}', 'void grow_forward(size_t n){if(!active_||n<context_size())throw std::logic_error("forward context growth");context_limit=n;if(!bounded_context)contexts.resize(n);source_aovl.grow_forward_frames(n);}')
s=s.replace('size_t(k)>=contexts.size()', 'size_t(k)>=context_size()')
s=s.replace('contexts[k]', 'context_at(k)')
s=change(s,'const auto& c=context_at(k);if(c.ordinal<0||c.ordinal>cutoff)return nullptr;', 'if(!context_present(k))return nullptr;const auto& c=context_at(k);if(c.ordinal<0||c.ordinal>cutoff)return nullptr;')
s=change(s,'        auto& cur=context_at(k);','''        if(bounded_context){
            expire_context(t);
            if(size_t(k)!=context_first+rolling_context.size())throw std::logic_error("nonchronological paired context");
            rolling_context.emplace_back();
            context_peak=std::max(context_peak,rolling_context.size());
        }
        auto& cur=context_at(k);''')
s=change(s,'if(old>=contexts.size()||contexts[old].ordinal<0||contexts[old].ordinal>=d)continue;', '''if(!context_present(old)){
                if(bounded_context)throw std::logic_error("active ledger missing context");
                continue;
            }
            if(context_at(old).ordinal<0||context_at(old).ordinal>=d)continue;''')
s=s.replace('contexts[old]', 'context_at(old)')
p.write_text(s)
p=root/'engine_aovl.cpp';s=p.read_text()
s=change(s,'struct ReplayState {','''struct ReplayState {
 bool current_packet_only=false;
 size_t packet_slot(size_t k)const{return current_packet_only?0:k;}
 size_t packet_count()const{return current_packet_only?1:size_t(N/2);}
''')
# Every access to the six canonical publication/trace buffers is current-event
# only on paired lanes. Other clients continue to get dense audit arrays.
for name,width in [('sense42_features',180),('sense42_clocks',80),('dl41_authority',3),('cap31_trace',12)]:
    s=s.replace(f'{name}.data()+{width}LL*k',f'{name}.data()+{width}LL*packet_slot(k)')
s=s.replace('sense42_clocks.begin()+80LL*k','sense42_clocks.begin()+80LL*packet_slot(k)')
for name in ['dl41_views','loss_views']:
    s=s.replace(name+'.data()+k*hg41::View{}.size()',name+'.data()+packet_slot(k)*hg41::View{}.size()')
    s=s.replace(name+'.begin()+k*v.size()',name+'.begin()+packet_slot(k)*v.size()')
s=change(s,'cap31_chosen[k]=chosen;','cap31_chosen[packet_slot(k)]=chosen;')
s=change(s,'a.cap31_chosen.assign(a.N/2,-1);a.cap31_trace.assign(12LL*(a.N/2),0);','a.cap31_chosen.assign(a.packet_count(),-1);a.cap31_trace.assign(12LL*a.packet_count(),0);')
s=s.replace('size_t(a.N/2)*hg41::View{}.size()', 'a.packet_count()*hg41::View{}.size()')
# inspect exact authority initialization
s=s.replace('a.dl41_authority.assign(3LL*(a.N/2),-1)', 'a.dl41_authority.assign(3LL*a.packet_count(),-1)')
s=s.replace('a.sense42_features.assign(180LL*(a.N/2),0);a.sense42_clocks.assign(80LL*(a.N/2),0);','a.sense42_features.assign(180LL*a.packet_count(),0);a.sense42_clocks.assign(80LL*a.packet_count(),0);')
s=change(s,'r.reciprocal.init(r.N/2);return 1;','r.reciprocal.init(r.N/2,r.current_packet_only);return 1;')
# original views are not exported on paired execution. Fail closed, never
# present a current slot as a retrospective array.
for name,var in [('cap31_trace_read','a'),('dl41_views','a'),('dl41_authority','a'),('hg42_read','a'),('ml_views','r')]:
    lines=s.splitlines(keepends=True);found=0
    for i,line in enumerate(lines):
        if line.startswith('extern "C" int '+name+'('):
            mark=f'if({var}.current_packet_only)return 0;'
            token='static_cast<ReplayState*>(ptr);' if var=='a' else 'static_cast<ReplayState*>(p);'
            assert token in line,(name,line)
            lines[i]=line.replace(token,token+mark,1);found+=1
    assert found==1,name
    s=''.join(lines)
# Called only on dedicated paired trading lane before any authority initialization.
s+='''\nextern "C" int hg_pair_bounded_packets(void*p){
 if(!p)return 0;auto&r=*static_cast<ReplayState*>(p);
 if(r.next!=r.start_j||r.dl41.enabled||r.reciprocal.enabled()||r.native_forward_schedule)return 0;
 r.current_packet_only=true;return 1;
}
extern "C" int64_t hg_pair_memory_stat(void*p,int k){
 if(!p)return -1;auto&r=*static_cast<ReplayState*>(p);
 if(k==0)return r.reciprocal.context_resident();
 if(k==1)return r.reciprocal.context_high_water();
 if(k==2)return r.dl41_views.capacity()*sizeof(int64_t)+r.loss_views.capacity()*sizeof(int64_t)+r.sense42_features.capacity()*sizeof(float)+r.sense42_clocks.capacity()*sizeof(int64_t)+r.cap31_trace.capacity()*sizeof(int64_t)+r.dl41_authority.capacity()*sizeof(int64_t)+r.cap31_chosen.capacity()*sizeof(int8_t);
 if(k==3)return sizeof(hg3::ContextRecord);
 return -1;
}
'''
# Expire only after the received quote has advanced the ledger. No future access.
s=change(s,'int64_t now=q[j].t;range05.receive','int64_t now=q[j].t;reciprocal.expire_context(now);range05.receive')
p.write_text(s)
