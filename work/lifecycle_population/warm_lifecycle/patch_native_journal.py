"""Preserve WU34 dispatch and replace report storage only; derive bounded codec."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);root=Path(__file__).resolve().parent
s=p.read_text()
def one(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError((a,s.count(a)))
 s=s.replace(a,b,1)
one('struct WU34Trace {',(root/'h06_journal_spool.hpp').read_text()+'\nstruct WU34Trace {')
for ty,name,tag in [('H06R4DRow','h06r4d_rows','4d'),('H06R4ERow','h06r4e_rows','4e'),('H06R4FRow','h06r4f_rows','4f'),('H06R4FPath','h06r4f_paths','4f_paths')]:
 one(f'std::vector<{ty}> {name};',f'wu35j::Journal<{ty}> {name}{{"{tag}"}};')
# Only append-complete rows are sealed. Active sequence references set a conservative prefix frontier.
one('  wu34_frame(j,gap);dispatch_h06(j,gap);','  wu34_frame(j,gap);dispatch_h06(j,gap);wu35_seal();')
one(' void dispatch_h06(int j,bool gap){',''' void wu35_seal(){
  h06r4d_rows.seal(h06r4d_rows.size());h06r4e_rows.seal(h06r4e_rows.size());
  if(h06r4f_rows.resident()>=wu35j::BLOCK||h06r4f_paths.resident()>=wu35j::BLOCK){
   size_t row=h06r4f_rows.size(),path=h06r4f_paths.size();
   for(const auto&a:h06r4b_active){if(a.seq_path>=0)path=std::min(path,size_t(a.seq_path));for(auto&p:a.seq_pending)row=std::min(row,p.row);}
   h06r4f_rows.seal(row);h06r4f_paths.seal(path);
  }
 }
 void dispatch_h06(int j,bool gap){''')
for name,ty in [('h06r4d_rows','H06R4DRow'),('h06r4e_rows','H06R4ERow'),('h06r4f_paths','H06R4FPath')]:
 one(f'std::memcpy(out,a.{name}.data(),n*sizeof({ty}));return 1;',f'try{{a.{name}.read(0,n,reinterpret_cast<{ty}*>(out));return 1;}}catch(...){{return 0;}}')
one('for(int64_t i=0;i<n;i++){auto&r=a.h06r4f_rows[i];std::memcpy(ids+i*15,&r,15*sizeof(int32_t));std::memcpy(features+i*29,r.x,29*sizeof(float));}return 1;',
'''try{std::array<H06R4FRow,wu35j::BLOCK> rows;for(int64_t i=0;i<n;){size_t k=std::min<int64_t>(rows.size(),n-i);a.h06r4f_rows.read(i,k,rows.data());for(size_t j=0;j<k;j++){auto&r=rows[j];std::memcpy(ids+(i+j)*15,&r,15*sizeof(int32_t));std::memcpy(features+(i+j)*29,r.x,29*sizeof(float));}i+=k;}return 1;}catch(...){return 0;}''')
# Explicit bounded disk report ABI. Existing final report interfaces above preserve legacy function signatures.
s+='''\nextern "C" int hg_wu35_report_range(void*p,int kind,uint64_t first,uint64_t count,void*out){
 try{if(!p||!out||count>65536)return 0;auto&r=*static_cast<ReplayState*>(p);
  switch(kind){case 0:r.h06r4d_rows.read(first,count,(H06R4DRow*)out);break;
  case 1:r.h06r4e_rows.read(first,count,(H06R4ERow*)out);break;
  case 2:r.h06r4f_rows.read(first,count,(H06R4FRow*)out);break;
  case 3:r.h06r4f_paths.read(first,count,(H06R4FPath*)out);break;default:return 0;}return 1;
 }catch(...){return 0;}
}
'''
old=(root/'native_reconstruct.cpp').read_text()
# Original codec retained solely as explicit engineering comparator.
legacy=old[:old.index('inline void apply(')]
for name,field in [('h06r4d_rows','drows'),('h06r4e_rows','erows'),('h06r4f_rows','frows'),('h06r4f_paths','paths')]:
 legacy=legacy.replace(f's.{field}=r.{name};',f's.{field}=r.{name}.full();')
s+=legacy+'\n}\n'
new=old[old.index('namespace wu34 {'):].replace('namespace wu34 {','namespace wu35 {').replace('wu34::','wu35::').replace('hg_wu34_','hg_wu35_').replace('0x34334f4c43484c54ULL','0x35334f4c43484c54ULL')
for ty,field in [('H06R4DRow','drows'),('H06R4ERow','erows'),('H06R4FRow','frows'),('H06R4FPath','paths')]:
 new=new.replace(f'std::vector<{ty}>{field}',f'wu35j::Snapshot<{ty}>{field}')
for name,field in [('h06r4d_rows','drows'),('h06r4e_rows','erows'),('h06r4f_rows','frows'),('h06r4f_paths','paths')]:
 new=new.replace(f's.{field}=r.{name};',f's.{field}=r.{name}.state();').replace(f'r.{name}=std::move(s.{field});',f'r.{name}.restore(std::move(s.{field}));')
new=new.replace('x.seq_path>=int(paths.size())','x.seq_path>=int(paths.size())||(x.seq_path>=0&&size_t(x.seq_path)<paths.sealed)').replace('p.row>=frows.size()||p.mask>7','p.row>=frows.size()||p.row<frows.sealed||p.mask>7')
new=new.replace('r->dispatch_h06(j,v[1]);r->next=j+1;','r->dispatch_h06(j,v[1]);r->wu35_seal();r->next=j+1;')
# Force externally bound 4U callbacks in reconstructed handle, never consume recorded bars.
new=new.replace('const char*outcalls,int64_t*stats){','const char*outcalls,int64_t*stats,H06R4UObserve realobs,H06R4UResolved realres){')
new=new.replace('if(!q||!frames||!calls||!stats||!outcalls','if(!realobs||!realres||!q||!frames||!calls||!stats||!outcalls')
new=new.replace('r->h06r4u_observe=wu35::uobs;r->h06r4u_resolved=wu35::ures;','r->h06r4u_observe=realobs;r->h06r4u_resolved=realres;')
a=new.index('  for(int i=0;i<nc;)');b=new.index('  r->wu34_trace=',a)
new=new[:a]+new[b:]
new=new.replace('if(!wu35::bars.empty()||fflush(r->wu34_trace->calls))','if(fflush(r->wu34_trace->calls))')
# Remove the old recorded-response path completely from WU35.
a=new.index('static thread_local std::map<');b=new.index('static int fill(',a);new=new[:a]+new[b:]
a=new.index('static int uobs(');b=new.index('struct BaseScope',a);new=new[:a]+new[b:];new=new.replace('wu34_quote_base=old;bars.clear();','wu34_quote_base=old;')
# Sync persisted journals only at explicit checkpoint boundaries.
new=new.replace('auto s=wu35::capture(*static_cast<ReplayState*>(p));','auto&r=*static_cast<ReplayState*>(p);r.h06r4d_rows.sync();r.h06r4e_rows.sync();r.h06r4f_rows.sync();r.h06r4f_paths.sync();auto s=wu35::capture(r);')
s+=new
s+='''\nextern "C" int hg_wu35_compare_parent(void*p,const uint8_t*data,uint64_t n){
 try{if(!p||!data)return 0;auto&r=*static_cast<ReplayState*>(p);auto legacy=wu34::capture(r);
  return wu34::pack(legacy)==std::vector<uint8_t>(data,data+n);
 }catch(...){return 0;}
}
extern "C" int hg_wu35_journal_stats(void*p,uint64_t*out){
 try{if(!p||!out)return 0;auto&r=*static_cast<ReplayState*>(p);
  auto put=[&](auto&j,int k){out[k]=j.size();out[k+1]=j.sealed();out[k+2]=j.resident();};
  put(r.h06r4d_rows,0);put(r.h06r4e_rows,3);put(r.h06r4f_rows,6);put(r.h06r4f_paths,9);return 1;
 }catch(...){return 0;}
}
'''
p.write_text(s)
