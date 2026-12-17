"""Compile original H03 formulas with nonmutating teaching/forecast observers.
Preserve source control, feature geometry and original model tables. Never fit.
"""
from pathlib import Path
import tempfile,subprocess
W=Path(__file__).resolve().parent;D=W/'original_h03'
def replace(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
s=(D/'engine.cpp').read_text()
s=replace(s,'extern "C" void run(','static void original_run(')
# Make the original independent simulated-policy memory receipts traceable to their source entry/anchor.
s=replace(s,'struct Anchor{int key,mark,peak;};','struct Anchor{int key,mark,peak,j;};')
s=replace(s,'struct Update{int witness,policy,key,mark,actual,perfect;};','struct Update{int witness,policy,key,mark,actual,perfect,fill,side,anchor;};')
s=replace(s,'anchors[k].push_back({kk,v,strict&&j<end?future[j+1-u]:NA});','anchors[k].push_back({kk,v,strict&&j<end?future[j+1-u]:NA,j});')
s=replace(s,'pending.push_back({witness,k,a.key,a.mark,actual,a.peak});','pending.push_back({witness,k,a.key,a.mark,actual,a.peak,u,sd,a.j});')
# Original simulated policy memory update occurs at the first subsequent entry.
s=replace(s,'if(r.perfect>0){b.vn[k]++;b.vv[k]+=r.perfect-r.mark;}}}','if(r.perfect>0){b.vn[k]++;b.vv[k]+=r.perfect-r.mark;}}if(memory_observer){int32_t m[]={r.fill,r.side,r.anchor,r.witness,u,r.policy,r.key,r.mark,r.actual,r.perfect};double x[]={b.an[0],b.an[1],b.av[0],b.av[1],b.vn[0],b.vn[1],b.vv[0],b.vv[1]};memory_observer(m,x);}}')
a=s.index('    for(int k=0;k<H;k++){auto &a=stats[');b=s.index('\n    if(audit)',a)
old=s[a:b]
assert 'a.r3+=mark(rq3+1)-bv' in old and 'a.step+=mark(stepj+1)-mark(j+1)' in old
s=s[:a]+'''    if(target_observer){int32_t md[]={i,u,sd,j,witness,baseline,rq3,rq8,stepj,st,bkt,firstj};double v14[]={1.,d,d*d,double(e3==1),double(e3==2),double(e8==1),double(e8==2),r3?double(mark(rq3+1)-bv):0.,r8?double(mark(rq8+1)-bv):0.,double(r3),double(r8),double(d>0),known(stepj)?double(mark(stepj+1)-mark(j+1)):0.,double(known(stepj))};target_observer(md,key,v14);}'''+s[b:]
assert 'stats[k*T+' not in s
# Capture original causal state and frozen predictions only. No future label in this packet.
anchor='   for(int k=1;k<K;k++)if(acts[k]&&!done[k]&&!race[k].active)'
s=replace(s,anchor,'''   if(event_observer){int32_t md[]={i,u,sd,j,st,ag,mk,rt,shorti,longi};double x[]={double(v),double(h),double(l),loc,rel[0],rel[1],rel[2],em,ab,sl,sa,bid,ask,spread,trend[0],trend[1],trend[2],eff[0],eff[1],eff[2],d,up,dn,ra3,ra8,win,step,double(support),double(ok),double(exitbase),double(ordered),double(exitstep)};double pred[50];for(int k=0;k<H;k++){Pred z0=a[k];double row[]={z0.n,z0.d,z0.up3,z0.dn3,z0.up8,z0.dn8,z0.r3,z0.r8,z0.win,z0.step};copy(row,row+10,pred+10*k);}double sr[]={sx.n,sx.d,sx.up3,sx.dn3,sx.up8,sx.dn8,sx.r3,sx.r8,sx.win,sx.step};copy(sr,sr+10,pred+40);int32_t act[K];for(int k=0;k<K;k++)act[k]=acts[k];event_observer(md,x,key,pred,act);}
'''+anchor)
s='#include <cstdint>\nusing EventObserver=void(*)(const int32_t*,const double*,const int*,const double*,const int32_t*);using TargetObserver=void(*)(const int32_t*,const int*,const double*);using MemoryObserver=void(*)(const int32_t*,const double*);static thread_local EventObserver event_observer=nullptr;static thread_local TargetObserver target_observer=nullptr;static thread_local MemoryObserver memory_observer=nullptr;\n'+s
s+='''\nextern "C" void observe_h03(const Q*q,int n,const int32_t*f,const int8_t*s,int N,const double*p,const double*sp,int16_t*req,int32_t*meta,int targets,int memory,EventObserver e,TargetObserver t,MemoryObserver m){event_observer=e;target_observer=t;memory_observer=m;original_run(q,n,f,s,N,p,sp,nullptr,req,meta,nullptr,targets,memory);event_observer=nullptr;target_observer=nullptr;memory_observer=nullptr;}\n'''
# Refine original collect and frozen evaluate expose their own event ordinals.
r=(D/'refine.cpp').read_text();r=replace(r,'extern "C" int collect(','static int original_collect(')
r=replace(r,'if(count>=maxrows)return;auto y=labels+count*Y;fill(y,y+Y,NA);','float y[Y];fill(y,y+Y,NA);')
r=replace(r,'copy(c.x,c.x+F,X+count*F);groups[count]=c.g;kind[count]=r;times[count]=p.t;count++;','if(refine_target){int32_t md[]={i,p.u,p.sd,j,p.end+1,p.ref,c.g,int(r)};refine_target(md,c.x,y);}count++;')
r=replace(r,'extern "C" void evaluate(','static void original_evaluate(')
r=replace(r,'pred[k]=v;}if(!rn){','pred[k]=v;}if(refine_event){int32_t md[]={i,p.u,p.sd,j,c.g,int(rn),c.age,c.mark,c.peak};refine_event(md,c.x,pred,enable+c.g*Y);}if(!rn){')
r='#include <cstdint>\nusing RefineTarget=void(*)(const int32_t*,const float*,const float*);using RefineEvent=void(*)(const int32_t*,const float*,const float*,const int8_t*);static thread_local RefineTarget refine_target=nullptr;static thread_local RefineEvent refine_event=nullptr;\n'+r
r+='''\nextern "C" int observe_refine_targets(const Q*q,int n,const int32_t*f,const int8_t*s,const int16_t*ref,int N,RefineTarget cb){refine_target=cb;int a=original_collect(q,n,f,s,ref,N,nullptr,nullptr,nullptr,nullptr,nullptr,0);refine_target=nullptr;return a;}
extern "C" void observe_refine_events(const Q*q,int n,const int32_t*f,const int8_t*s,const int16_t*ref,int N,const float*coef,const int8_t*enable,int16_t*requests,RefineEvent cb){refine_event=cb;original_evaluate(q,n,f,s,ref,N,coef,enable,requests);refine_event=nullptr;}
'''
for name,source in [('h03_competing_readonly',s),('h03_refine_readonly',r),('h03_forensic_readonly',(D/'forensic.cpp').read_text())]:
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'src.cpp';p.write_text(source);subprocess.run(['g++','-std=c++17','-O3','-DNDEBUG','-shared','-fPIC',str(p),'-o',str(W/(name+'.so'))],check=True)
