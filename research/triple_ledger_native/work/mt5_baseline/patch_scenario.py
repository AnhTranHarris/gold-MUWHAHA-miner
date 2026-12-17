from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
# Use fixed capacity at both prior-quote routing and actual fill admission.
replace('const auto tier=hg::governor::tier(int64_t(std::llround(st.bal)));','const auto tier=hg::governor::Tier{1,st.bal>0?1:0};')
replace('const auto tier=cap_mode==2?hg::governor::tier(int64_t(std::llround(st.bal))):hg::governor::Tier{1,cap_mode==1&&st.bal<10000000.?1:3};','const auto tier=hg::governor::Tier{1,st.bal>0?1:0};')
# The native entry decision reads the preceding quote. Execute fixed horizon on
# the first available quote at or after deadline; retain all original observers.
replace('p.gap|=gap;int64_t cap=q[p.f].t+CUT;', 'p.gap|=gap;int64_t cap=q[p.f].t+MAXAGE;')
replace('if(ready(p.order,j,now,delay_for(p.f,p.s))){close(p,j);open.erase(open.begin()+k);continue;}++k;}', 'if(now-q[p.f].t>=MAXAGE){timer(p,q[p.f].t+MAXAGE);close(p,j);open.erase(open.begin()+k);continue;}++k;}')
# Add a compact settlement log in the same native settlement callback, so
# reports never reconstruct hypothetical trades or use archived opportunities.
replace('bool native_forward_schedule=false;', '''bool native_forward_schedule=false;
 struct BaselineTrade {int64_t id,fill,exit,side,units,entry_ms,exit_ms,entry_price,exit_price,net,balance,gap;};
 std::vector<BaselineTrade> baseline_trades;''')
replace('st.bal+=p.units*net;watchdog_journal.settle', '''st.bal+=p.units*net;
 baseline_trades.push_back({p.i,p.f,j,p.s,p.units,q[p.f].t,q[j].t,p.s?q[p.f].b:q[p.f].a,p.s?q[j].a:q[j].b,p.units*net,int64_t(std::llround(st.bal)),p.gap});
 watchdog_journal.settle''')
s+='''\nextern "C" int hg_bl_count(void*p){return p?int(static_cast<ReplayState*>(p)->baseline_trades.size()):-1;}
extern "C" int hg_bl_copy(void*p,int start,int count,int64_t*out){if(!p||start<0||count<0||(!out&&count))return 0;auto&a=*static_cast<ReplayState*>(p);if(size_t(start)+count>a.baseline_trades.size())return 0;static_assert(sizeof(ReplayState::BaselineTrade)==12*sizeof(int64_t));if(count)std::memcpy(out,a.baseline_trades.data()+start,count*sizeof(ReplayState::BaselineTrade));return 1;}
extern "C" int hg_bl_state(void*p,double*out){if(!p||!out)return 0;auto&a=*static_cast<ReplayState*>(p);std::memcpy(out,&a.st,sizeof(State));return 1;}\n'''
p.write_text(s)
