"""Storage-only sparse menu residency; retirement after durable observer delivery."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def rep(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError((a,s.count(a)))
 s=s.replace(a,b)
s='#include <map>\n'+s
rep('std::vector<std::vector<VirtualHftMenu>> vm7,vm9;','std::map<int,std::vector<VirtualHftMenu>> vm7,vm9;')
rep('std::vector<std::vector<VirtualPlerciMenu>> vmE;','''std::map<int,std::vector<VirtualPlerciMenu>> vmE;
 int vm_retired_frontier=0;
 int64_t vm_resident_rows=0,vm_peak_rows=0,vm_peak_bytes=0,vm_retired_rows=0;''')
rep('if(id>=int(vv.size())||i>=int(vv[id].size()))return false;\n  const auto&r=vv[id][i];','auto it=vv.find(id);if(it==vv.end()||i>=int(it->second.size()))return false;\n  const auto&r=it->second[i];')
rep('if(!a.plerci_journal.enabled||id<0||id>=int(a.vmE.size())||k<0||c<0||c>=a.next||!m||!v||k>=int(a.vmE[id].size()))return false;\n const auto&r=a.vmE[id][k];','if(!a.plerci_journal.enabled||id<0||k<0||c<0||c>=a.next||!m||!v)return false;\n auto it=a.vmE.find(id);if(it==a.vmE.end()||k>=int(it->second.size()))return false;\n const auto&r=it->second[k];')
rep('if(a.vm7.empty()){a.vm7.resize(a.N);a.vm9.resize(a.N);a.vmE.resize(a.N);}','')
rep('if(!r.vm7.empty()){r.vm7.resize(Nnew);r.vm9.resize(Nnew);r.vmE.resize(Nnew);}','')
for name in ('vm7','vm9','vmE'):
 rep(f'a.{name}[id].push_back(r);',f'a.{name}[id].push_back(r);++a.vm_resident_rows;')
rep('a.vm_frontier+=n;return 1;','''a.vm_frontier+=n;
  a.vm_peak_rows=std::max(a.vm_peak_rows,a.vm_resident_rows);
  int64_t bytes=0;
  for(const auto& x:a.vm7)bytes+=x.second.capacity()*sizeof(ReplayState::VirtualHftMenu);
  for(const auto& x:a.vm9)bytes+=x.second.capacity()*sizeof(ReplayState::VirtualHftMenu);
  for(const auto& x:a.vmE)bytes+=x.second.capacity()*sizeof(ReplayState::VirtualPlerciMenu);
  a.vm_peak_bytes=std::max(a.vm_peak_bytes,bytes);
  return 1;''')
s+='''
// Observer commits before calling this function. Native identities and
// cumulative counters remain unchanged; only expired immutable menu rows go.
extern "C" int hg_forward_virtual_menu_expire(void*p,int cutoff){
 if(!p)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(a.next<=0||cutoff!=a.next-1||a.failed||a.finalized)return 0;
 const int64_t oldest=a.q[cutoff].t-120000;
 auto remove=[&](auto& map,int id){auto i=map.find(id);if(i!=map.end()){int64_t n=i->second.size();a.vm_retired_rows+=n;a.vm_resident_rows-=n;map.erase(i);}};
 while(a.vm_retired_frontier<a.vm_frontier){
  int id=a.vm_retired_frontier;if(a.q[a.f[id]].t>=oldest)break;
  remove(a.vm7,id);remove(a.vm9,id);remove(a.vmE,id);++a.vm_retired_frontier;
 }
 return a.vm_resident_rows+a.vm_retired_rows==int64_t(a.vm_rows7)+a.vm_rows9+a.vm_rowsE;
}
extern "C" int hg_forward_virtual_menu_memory(void*p,int64_t*out){
 if(!p||!out)return 0;auto&a=*static_cast<ReplayState*>(p);
 out[0]=a.vm_frontier;out[1]=a.vm_retired_frontier;out[2]=a.vm_resident_rows;out[3]=a.vm_retired_rows;
 out[4]=a.vm_peak_rows;out[5]=a.vm_peak_bytes;out[6]=a.vm7.size()+a.vm9.size()+a.vmE.size();
 return 1;
}
'''
p.write_text(s)
