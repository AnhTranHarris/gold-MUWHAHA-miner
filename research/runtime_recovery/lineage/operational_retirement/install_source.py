"""Current source schedule and open projection only, with online coverage.
The legacy research reader remains separate and retains exact artifacts.
"""
from pathlib import Path
import re,sys
p=Path(sys.argv[1])/'engine_aovl.cpp';s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
rep('bool current_packet_only=false;', '''bool current_packet_only=false;
 bool operational_source=false;int source_now_fill=INT_MAX,source_now_ordinal=-1;
 std::map<int,std::array<int64_t,COLS>> source_order_rows;size_t source_order_peak=0;
 int source_fill_at(int id)const{return operational_source?(id/2==source_now_ordinal?source_now_fill:INT_MAX):f[id];}
 int source_side_at(int id)const{return operational_source?id%2:side[id];}
 int64_t* source_row(int id){auto [it,created]=source_order_rows.try_emplace(id);if(created){it->second.fill(0);std::fill_n(it->second.data()+1,4,-1);source_order_peak=std::max(source_order_peak,source_order_rows.size());}return it->second.data();}
 void retire_source_orders(){for(auto it=source_order_rows.begin();it!=source_order_rows.end();)if(it->first==owner_local_id)++it;else it=source_order_rows.erase(it);}
''')
a=s.index(' void advance(int limit)');b=s.index(' void finish(){',a);body=s[a:b]
body=re.sub(r'(?<![\w.])f\[([^\[\]]+)\]',r'source_fill_at(\1)',body)
body=re.sub(r'(?<![\w.])side\[([^\[\]]+)\]',r'source_side_at(\1)',body)
body=body.replace('auto row=[&](int i){return out+int64_t(i)*COLS;};','auto row=[&](int i){return operational_source?source_row(i):out+int64_t(i)*COLS;};')
body=body.replace('int native_direction=-2;','int native_direction=-2;if(operational_source){source_now_fill=INT_MAX;source_now_ordinal=-1;}')
old='native_dynamic_fills[cursor]=native_dynamic_fills[cursor+1]=j;';assert body.count(old)==1;body=body.replace(old,'if(operational_source){source_now_fill=j;source_now_ordinal=cursor/2;}else native_dynamic_fills[cursor]=native_dynamic_fills[cursor+1]=j;')
old='joint_entry_journal[k]={k,j-1,dt,state,entry_parent,chosen,proposed,applied};';assert body.count(old)==1;body=body.replace(old,'if(operational_source){if(chosen!=proposed||proposed!=applied)throw std::logic_error("operational joint parity failed");}else '+old)
old='  if(reciprocal.aovl().enabled())reciprocal.observe_aovl(q,j,dl41,loss_book);';assert body.count(old)==1;body=body.replace(old,'  if(operational_source)retire_source_orders();\n'+old)
s=s[:a]+body+s[b:]
rep('if(r.off7[r.N]||r.off9[r.N]||r.offE[r.N]||r.cap31_cond||r.cap31_mode)return 0;', 'if((!r.operational_source&&(r.off7[r.N]||r.off9[r.N]||r.offE[r.N]))||r.cap31_cond||r.cap31_mode)return 0;')
rep('r.receipt.resize(size_t(Nnew)*COLS);for(int i=oldN;i<Nnew;++i)std::fill_n(r.receipt.data()+size_t(i)*COLS+1,4,-1);','if(!r.operational_source){r.receipt.resize(size_t(Nnew)*COLS);for(int i=oldN;i<Nnew;++i)std::fill_n(r.receipt.data()+size_t(i)*COLS+1,4,-1);}')
rep('if(r.joint_entry_consumer)r.joint_entry_journal.resize(k,{-1,-1,-1,-1,-1,-1,-1,-1});','if(r.joint_entry_consumer&&!r.operational_source)r.joint_entry_journal.resize(k,{-1,-1,-1,-1,-1,-1,-1,-1});')
rep('r.native_dynamic_fills.resize(Nnew,INT_MAX);r.native_dynamic_sides.resize(Nnew);for(int i=0;i<Nnew;i++)r.native_dynamic_sides[i]=i%2;r.native_empty_offsets.resize(size_t(Nnew)+1,0);\n   r.side=r.native_dynamic_sides.data();r.off7=r.off9=r.offE=r.native_empty_offsets.data();r.N=Nnew;','if(!r.operational_source){r.native_dynamic_fills.resize(Nnew,INT_MAX);r.native_dynamic_sides.resize(Nnew);for(int i=0;i<Nnew;i++)r.native_dynamic_sides[i]=i%2;r.native_empty_offsets.resize(size_t(Nnew)+1,0);r.side=r.native_dynamic_sides.data();r.off7=r.off9=r.offE=r.native_empty_offsets.data();}r.N=Nnew;')
rep('std::fill(r.native_dynamic_fills.begin()+r.cursor,r.native_dynamic_fills.end(),r.n);return 1;','if(!r.operational_source)std::fill(r.native_dynamic_fills.begin()+r.cursor,r.native_dynamic_fills.end(),r.n);return 1;')
rep('return r.native_forward_schedule&&k>=0&&k<r.N/2&&r.f[2*k]<r.n?r.f[2*k]:-1;','return !r.operational_source&&r.native_forward_schedule&&k>=0&&k<r.N/2&&r.f[2*k]<r.n?r.f[2*k]:-1;')
rep('r.joint_entry_journal.assign(r.N/2,{-1,-1,-1,-1,-1,-1,-1,-1});return 1;','if(!r.operational_source)r.joint_entry_journal.assign(r.N/2,{-1,-1,-1,-1,-1,-1,-1,-1});return 1;')
rep('if(!r.joint_entry_consumer||n!=int(r.joint_entry_journal.size()))return 0;', 'if(r.operational_source||!r.joint_entry_consumer||n!=int(r.joint_entry_journal.size()))return 0;')
rep('r.owner_step=step;r.owner_views=views;r.owner_context=ctx;', '''if(tl_rolling::operational()){if(!r.current_packet_only||r.rt.p||r.r08_financial_receive||r.cap31_mode||r.cap31_cond||r.advanced.enabled()||r.range05.enabled()||r.range05full.enabled())return 0;r.operational_source=true;std::vector<int64_t>().swap(r.receipt);}
 r.owner_step=step;r.owner_views=views;r.owner_context=ctx;''')
# Refuse a caller attempting to pull historical dense output after opting out.
old=next(x for x in s.splitlines() if x.startswith('extern "C" int hg_event_read('))
assert 'static_cast<ReplayState*>(p)->expose' in old
rep(old,old.replace('static_cast<ReplayState*>(p)->expose','if(static_cast<ReplayState*>(p)->operational_source)return 0;static_cast<ReplayState*>(p)->expose'))
s+='''
extern "C" int64_t hg_source_operational_stat(void*p,int k){if(!p)return -1;auto&r=*static_cast<ReplayState*>(p);switch(k){case 0:return r.operational_source;case 1:return r.source_order_rows.size();case 2:return r.source_order_peak;case 3:return r.receipt.capacity()*sizeof(int64_t);case 4:return r.native_dynamic_fills.capacity()*sizeof(int);case 5:return r.joint_entry_journal.capacity()*sizeof(r.joint_entry_journal[0]);case 6:return r.native_dynamic_sides.capacity()+r.native_empty_offsets.capacity()*sizeof(int);default:return -1;}}
'''
p.write_text(s)
