"""Source-exact optional metadata-only delivery and batched observer QC.
Original recipient ABI retained; no trading authority or forecast changes.
"""
import sys,re
from pathlib import Path
mode=sys.argv[1];target=Path(sys.argv[2])
def patch(path,fn):
    old=path.read_text();new=fn(old)
    if old==new:raise ValueError(path)
    if path.is_symlink():path.unlink()
    path.write_text(new)
def one(s,a,b):
    if s.count(a)!=1:raise ValueError((a,s.count(a)))
    return s.replace(a,b)
if mode=='headers':
    def aovl(s):
        a='bool read(const Students&students,int r,int rs,int t,int ts,size_t i,int64_t cutoff,int64_t*out,double*hist,double*path,float*r1out)const{'
        s=one(s,a,a.replace('float*r1out)','float*r1out,bool metadata_only=false)'))
        a='||!out||!hist||!path||!r1out)return false;'
        # Exact target in the final native recipient reader.
        start=s.index('bool read(const Students&students,int r,int rs,int t,int ts,size_t i,int64_t cutoff,int64_t*out,double*hist,double*path,float*r1out,bool metadata_only=false)const{')
        b=s[start:];b=one(b,a,'||!out||(!metadata_only&&(!hist||!path||!r1out)))return false;')
        b=one(b,'std::copy(f.history.begin(),f.history.end(),hist);','if(metadata_only)return true;\n  std::copy(f.history.begin(),f.history.end(),hist);')
        return s[:start]+b
    def coop(s):
        a='bool aovl_read(int r,int rs,int t,int ts,int i,int64_t cutoff,int64_t*out,double*h,double*p,float*r1)const{return source_aovl.read(students,r,rs,t,ts,i,cutoff,out,h,p,r1);}'
        return one(s,a,a+'\n    bool aovl_identity(int r,int rs,int t,int ts,int i,int64_t cutoff,int64_t*out)const{return source_aovl.read(students,r,rs,t,ts,i,cutoff,out,nullptr,nullptr,nullptr,true);}')
    patch(target/'aovl_native.hpp',aovl);patch(target/'cooperative_learning.hpp',coop)
elif mode=='engine':
    s=target.read_text()
    names=('hg_hft_lifecycle_recipient','hg_plerci_recipient','hg_trail_received_recipient','hg_watchdog_received_recipient','hg_r03_received_recipient','hg_hft_menu_recipient','hg_plerci_menu_recipient')
    for name in names:
        lines=s.splitlines(keepends=True)
        ix=[i for i,x in enumerate(lines) if 'extern "C" int '+name+'(' in x]
        if len(ix)!=1:raise ValueError((name,ix))
        i=ix[0];x=lines[i]
        pat=r'a\.reciprocal\.aovl_read\(r,rs,t,ts,lane,c,lm,(?:hist,path|h,z),r1\)'
        x,n=re.subn(pat,'a.reciprocal.aovl_identity(r,rs,t,ts,lane,c,lm)',x)
        if n!=1:raise ValueError((name,n))
        lines[i]=x;s=''.join(lines)
    s+='''
// Native batch verifier: invoke the original individual recipient ABI,
// including strict rejection at its exact maturity boundary. Compare each
// immutable source record and recipient identity against the original source
// delivered to Python. Do not aggregate or suppress any independent record.
extern "C" int hg_verify_recipient_batch(void*p,int fam,int r,int rs,int t,int ts,int lane,int64_t cut,const int64_t*ident,int n,const uint64_t*rows){
 if(!p||!ident||!rows||n<=0||fam<0||fam>=5)return 0;
 using Fn=int(*)(void*,int,int,int,int,int,int,int64_t,int64_t*,double*);
 static const Fn fns[]={hg_hft_lifecycle_recipient,hg_plerci_recipient,hg_trail_received_recipient,hg_watchdog_received_recipient,hg_r03_received_recipient};
 static const int mw[]={13,12,24,18,24},vw[]={5,60,128,8,12},ready[]={11,9,7,5,5};
 auto fn=fns[fam];int64_t out[38];double values[128];
 for(int i=0;i<n;++i){
  const auto* rec=rows+3LL*i;
  if(rec[0]>uint64_t(INT32_MAX)||!rec[1]||!rec[2])return -(i+1);
  int row=int(rec[0]);const auto*m=reinterpret_cast<const int64_t*>(uintptr_t(rec[1]));const auto*v=reinterpret_cast<const double*>(uintptr_t(rec[2]));
  if(!fn(p,r,rs,t,ts,lane,row,cut,out,values))return -(i+1);
  for(int j=0;j<mw[fam];++j)if(out[j]!=m[j])return -(i+1);
  for(int j=0;j<14;++j)if(out[mw[fam]+j]!=ident[j])return -(i+1);
  for(int j=0;j<vw[fam];++j)if(values[j]!=v[j])return -(i+1);
  int64_t early=std::max(std::max(ident[5],ident[10]),m[ready[fam]]);
  if(fn(p,r,rs,t,ts,lane,row,early,out,values))return -(i+1);
 }
 return 1;
}
'''
    target.write_text(s)
else:raise ValueError(mode)
