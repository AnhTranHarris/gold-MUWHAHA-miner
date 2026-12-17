"""Publish original mature virtual menus to existing native lifecycle recipients.
Read-only original source path; no new decision rules or authority."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def put(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b)
put(' ForwardHft forward_hft=nullptr;', ''' struct VirtualHftMenu{int j=0,row=0,n=0,trend=0;std::array<int32_t,4>fixed{};std::array<int32_t,71>actions{};std::array<float,213>values{};};
 struct VirtualPlerciMenu{int j=0,row=0,kind=0;std::array<float,65>values{};};
 std::vector<std::vector<VirtualHftMenu>> vm7,vm9;
 std::vector<std::vector<VirtualPlerciMenu>> vmE;
 int vm_frontier=0,vm_rows7=0,vm_rows9=0,vm_rowsE=0;
 ForwardHft forward_hft=nullptr;''')
put(' const int*off=family==7?a.off7:a.off9;const int*jj=family==7?a.j7:a.j9;', ''' if(a.forward_hft){
  const auto& vv=family==7?a.vm7:a.vm9;
  if(id>=int(vv.size())||i>=int(vv[id].size()))return false;
  const auto&r=vv[id][i];if(r.j>=c)return false;
  m[0]=family;m[1]=id;m[2]=a.f[id];m[3]=a.side[id];m[4]=r.j;m[5]=r.row;m[6]=r.n;m[7]=r.trend;
  std::copy_n(r.fixed.data(),4,m+8);std::copy_n(r.actions.data(),71,actions);std::copy_n(r.values.data(),213,values);return true;
 }
 const int*off=family==7?a.off7:a.off9;const int*jj=family==7?a.j7:a.j9;''')
old='static bool plerci_menu(const ReplayState&a,int id,int k,int64_t c,int64_t*m,float*v){'
put(old,old+'''if(a.forward_protection){
 if(!a.plerci_journal.enabled||id<0||id>=int(a.vmE.size())||k<0||c<0||c>=a.next||!m||!v||k>=int(a.vmE[id].size()))return false;
 const auto&r=a.vmE[id][k];if(r.j>=c)return false;
 m[0]=id;m[1]=a.f[id];m[2]=a.side[id];m[3]=r.j;m[4]=r.kind;m[5]=r.row;
 std::copy_n(r.values.data(),65,v);return true;
 }''')
s+='''
// Each batch consists of genuinely received, endpoint-mature pairs in their
// native ledger identity. Original static-layout forecast source arrays.
extern "C" int hg_forward_virtual_menus(void*p,int first,int n,const int*o7,const int*j7,const int8_t*fixed,const int*oA,const int8_t*act,const int8_t*trend,const float*pred,const int*o9,const int*j9,const float*score9,const float*pred9,const uint8_t*mask9,const int*oe,const int*je,const int8_t*kind,const float*pe){
 if(!p||n<=0||first<0)return 0;auto&a=*static_cast<ReplayState*>(p);
 if(!a.forward_hft||!a.forward_protection||first!=a.vm_frontier||first+n>a.cursor||a.next<=0||a.finalized||a.failed)return 0;
 try{
  if(a.vm7.empty()){a.vm7.resize(a.N);a.vm9.resize(a.N);a.vmE.resize(a.N);}
  for(int k=0;k<n;++k){
   int id=first+k;if(a.q[a.next-1].t<=a.q[a.f[id]].t+CUT)return 0;
   auto valid=[&](int j){return j>a.f[id]&&j<a.next&&a.q[j].t-a.q[a.f[id]].t<CUT;};
   for(int h=o7[k];h<o7[k+1];++h){
    if(!valid(j7[h])||oA[h+1]-oA[h]<0||oA[h+1]-oA[h]>71)return 0;
    ReplayState::VirtualHftMenu r{};r.j=j7[h];r.row=a.vm_rows7++;r.n=oA[h+1]-oA[h];r.trend=trend[h];r.actions.fill(-1);
    std::copy_n(fixed+4LL*h,4,r.fixed.data());std::copy_n(act+oA[h],r.n,r.actions.data());std::copy_n(pred+3LL*oA[h],3*r.n,r.values.data());a.vm7[id].push_back(r);
   }
   for(int h=o9[k];h<o9[k+1];++h){
    if(!valid(j9[h]))return 0;ReplayState::VirtualHftMenu r{};r.j=j9[h];r.row=a.vm_rows9++;r.n=13;r.fixed.fill(-1);r.actions.fill(-1);
    for(int k0=0;k0<13;++k0){r.actions[k0]=k0;r.values[3*k0]=score9[13LL*h+k0];r.values[3*k0+1]=pred9[13LL*h+k0];r.values[3*k0+2]=mask9[13LL*h+k0];}a.vm9[id].push_back(r);
   }
   for(int h=oe[k];h<oe[k+1];++h){if(!valid(je[h]))return 0;ReplayState::VirtualPlerciMenu r{};r.j=je[h];r.row=a.vm_rowsE++;r.kind=kind[h];std::copy_n(pe+65LL*h,65,r.values.data());a.vmE[id].push_back(r);}
  }
  a.vm_frontier+=n;return 1;
 }catch(...){return 0;}
}
extern "C" int hg_forward_virtual_menu_stat(void*p,int k){if(!p)return -1;auto&a=*static_cast<ReplayState*>(p);switch(k){case 0:return a.vm_frontier;case 1:return a.vm_rows7;case 2:return a.vm_rows9;case 3:return a.vm_rowsE;default:return -1;}}
'''
p.write_text(s)
