"""Generate the sealed native source overlay from the previous exact checkpoint."""
from pathlib import Path
l=Path(__file__).resolve().parent.parent
p=l/'chronological_delivery/maturity_packet.hpp';s=p.read_text()
def replace(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError('source anchor '+a)
 s=s.replace(a,b)
replace('std::array<int32_t,4> exits{};', '''std::array<int32_t,4> exits{};
 // Actual ledger V1 only, double precision: preserve absolute ordinals at >2^24.
 std::array<double,24> v1{};std::array<int64_t,5> v1meta{};''')
replace('const float*x,bool full){','const float*x,bool full,bool actual_v1=false){')
replace('float run[2]={0,0};','''float run[2]={0,0};
 double v1run[2]={0,0};int64_t witness=-1,v1gap=0;
 if(actual_v1)out.v1.fill(std::numeric_limits<double>::quiet_NaN());''')
replace('int64_t dt=q[j].t-q[f].t;', '''int64_t dt=q[j].t-q[f].t;
  if(actual_v1&&witness<0){v1gap=gap;if(dt>=30000)witness=j;}''')
replace('if(!full)continue;', '''if(actual_v1){
    double m=v;double*y=out.v1.data()+12*s;
    if(j==f+1){y[0]=y[3]=m;y[1]=j;y[2]=dt;y[4]=std::min(double(q[f].b-q[f].a-2),m);y[5]=-1;y[6]=y[7]=y[8]=y[9]=y[11]=0;}
    if(m>y[0]){y[0]=m;y[1]=j;y[2]=dt;y[4]=std::min(double(q[f].b-q[f].a-2),std::min(y[3],m));}
    y[3]=std::min(y[3],m);y[11]=std::max(y[11],y[0]-m);
    if(m>0){if(y[5]<0)y[5]=dt;y[7]++;y[6]+=dwell;if(j==f+1||y[10]<=0)y[8]++;v1run[s]+=dwell;y[9]=std::max(y[9],v1run[s]);}
    else v1run[s]=0;
    y[10]=m;
   }
   if(!full)continue;''')
replace('out.meta={int(j<n&&j>f+1),int32_t(std::min<int64_t>(INT32_MAX,gap))};','''out.meta={int(j<n&&j>f+1),int32_t(std::min<int64_t>(INT32_MAX,gap))};
 if(actual_v1){if(witness<0){v1gap=gap;if(j<n)witness=j;}out.v1meta={j-f-1,int(witness>=0),v1gap,int(j>f+1&&witness>=0&&v1gap<=2000),witness};}''')
replace('template<class T,size_t N>bool same', '''// Exact scalar ledger grading, only once both actual and virtual are mature.
inline bool v1_grade(int side,int64_t cash,int64_t ms,int64_t es,int64_t exit,const double*z,const int64_t*m,double*out){
 if(side<0||side>1)return false;
 double nan=std::numeric_limits<double>::quiet_NaN(), b=z[0],s=z[12];std::fill_n(out,11,nan);
 bool valid=std::isfinite(b)&&std::isfinite(s)&&m[1]==1&&exit>=0;
 bool comp=valid&&es-ms>=0&&es-ms<=30000;out[5]=comp;out[10]=m[3];
 if(!valid)return true;
 out[0]=std::max(b,s);out[1]=std::max(0.,out[0]);out[2]=side?s:b;out[3]=side?b:s;out[4]=out[0]-out[2];
 if(comp){out[6]=out[2]-cash;out[7]=out[0]-cash;out[8]=out[1]-cash;if(out[6]<0)return false;}
 if((b>0)!=(s>0))out[9]=side?s>0:b>0;
 return true;
}
template<class T,size_t N>bool same''')
p.write_text(s)
p=l/'cooperative_event_owner/aovl_native.hpp';s=p.read_text()
replace('History history{};R1 r1{};','std::shared_ptr<History> history;R1 r1{};')
replace('HistFn history=nullptr;OracleFn oracle=nullptr;GradeFn grade=nullptr;', '''HistFn history=nullptr;OracleFn oracle=nullptr;GradeFn grade=nullptr;
 const bool v1_history_audit=std::getenv("TL_V1_HISTORY_AUDIT")&&std::string(std::getenv("TL_V1_HISTORY_AUDIT"))=="1";
 const bool early_check=std::getenv("TL_EARLY_PACKET_CHECK")&&std::string(std::getenv("TL_EARLY_PACKET_CHECK"))=="1";
 uint64_t v1_history_calls=0,v1_history_avoided=0,v1_maturity_calls=0,v1_grade_calls=0,v1_oracle_checked=0,v1_grade_checked=0;''')
replace('~Connection(){profiling.report();', '''~Connection(){fprintf(stderr,"EARLY_V1 history_calls=%llu history_avoided=%llu fused_oracle=%llu scalar_grade=%llu oracle_checks=%llu grade_checks=%llu\\n",(unsigned long long)v1_history_calls,(unsigned long long)v1_history_avoided,(unsigned long long)v1_maturity_calls,(unsigned long long)v1_grade_calls,(unsigned long long)v1_oracle_checked,(unsigned long long)v1_grade_checked);profiling.report();''')
replace('if(history(q,d+1,f.history.data())!=1)throw std::logic_error("original V1 history failed");for(double v:f.history)if(!std::isfinite(v))throw std::logic_error("V1 history nonfinite");', '''if(v1_history_audit){f.history=std::make_shared<History>();if(history(q,d+1,f.history->data())!=1)throw std::logic_error("diagnostic V1 history failed");for(double v:*f.history)if(!std::isfinite(v))throw std::logic_error("V1 history nonfinite");++v1_history_calls;}else ++v1_history_avoided;''')
assert s.count('std::copy(f.history.begin(),f.history.end(),hist);')==2
s=s.replace('std::copy(f.history.begin(),f.history.end(),hist);','std::copy(f.history->begin(),f.history->end(),hist);')
replace('if(f.decision<0||f.decision>cutoff)return false;out[0]=k;', 'if(!f.history||f.decision<0||f.decision>cutoff)return false;out[0]=k;')
replace('if(f.decision>=cutoff)return false;\n  auto cash=', 'if(!f.history||f.decision>=cutoff)return false;\n  auto cash=')
replace('MaturityPacket mature(const Q*q,int j,int f,const float*x){','MaturityPacket mature(const Q*q,int j,int f,const float*x,bool actual_v1=false){')
replace('tl_chrono::scan(q,j+1,f,exec?x:nullptr,true);','tl_chrono::scan(q,j+1,f,exec?x:nullptr,true,actual_v1);')
replace('if(oracle(q,j+1,a.fill,z.path.data(),z.meta.data())!=1||!z.meta[1]||z.meta[4]>j)throw std::logic_error("V1 original oracle failed");auto packet=mature(q,j,a.fill,frames.at(a.id/2).r2.data());', '''auto packet=mature(q,j,a.fill,frames.at(a.id/2).r2.data(),true);z.path=packet.v1;z.meta=packet.v1meta;++v1_maturity_calls;if(!z.meta[1]||z.meta[4]>j)throw std::logic_error("V1 native witness");if(early_check){Path rp{};Meta rm{};if(oracle(q,j+1,a.fill,rp.data(),rm.data())!=1||!tl_chrono::same(rp,z.path)||rm!=z.meta)throw std::logic_error("V1 fused oracle parity");++v1_oracle_checked;}''')
replace('if(grade(a.id,a.side,a.unit_cash,a.ms,a.settle_ms,a.fill,a.settle,z.path.data(),z.meta.data(),z.grade.data())!=1)throw std::logic_error("original V1 grader failed");', '''if(!tl_chrono::v1_grade(a.side,a.unit_cash,a.ms,a.settle_ms,a.settle,z.path.data(),z.meta.data(),z.grade.data()))throw std::logic_error("native V1 grade failed");++v1_grade_calls;if(early_check){std::array<double,11> ref{};if(grade(a.id,a.side,a.unit_cash,a.ms,a.settle_ms,a.fill,a.settle,z.path.data(),z.meta.data(),ref.data())!=1||!tl_chrono::same(ref,z.grade))throw std::logic_error("V1 grade parity");++v1_grade_checked;}''')
# Canonical direct native V4 uses aovl30's header coefficients and router. Normal
# execution checks packet finiteness/gates only; reference re-evaluation opt-in.
replace('static void verify_v4_router(V4&v){','''void verify_v4_router(V4&v){if(!early_check){for(float x:v)if(!std::isfinite(x))throw std::logic_error("V4 packet nonfinite");if((v[325]!=0&&v[325]!=1)||(v[328]!=0&&v[328]!=1))throw std::logic_error("V4 route domain");return;}''')
# Remove the obsolete V1 history ABI implementation entirely. Older offline
# consumers must use the sealed predecessor. Keep only fail-closed ABI stubs.
replace('std::shared_ptr<History> history;','')
replace('HistFn history=nullptr;OracleFn oracle=nullptr;', 'bool source_bound=false;OracleFn oracle=nullptr;')
replace(' const bool v1_history_audit=std::getenv("TL_V1_HISTORY_AUDIT")&&std::string(std::getenv("TL_V1_HISTORY_AUDIT"))=="1";\n','')
replace('bool enabled()const{return history!=nullptr;}','bool enabled()const{return source_bound;}')
replace('history=h;oracle=o;', 'source_bound=true;oracle=o;')
replace('if(enabled()||!n||!h||!o||!g||bool(f)!=bool(l))','if(enabled()||!n||(early_check&&(!o||!g))||bool(f)!=bool(l))')
replace('source_bound=true;oracle=o;grade=g;', 'source_bound=true;oracle=early_check?o:nullptr;grade=early_check?g:nullptr;')

replace('if(v1_history_audit){f.history=std::make_shared<History>();if(history(q,d+1,f.history->data())!=1)throw std::logic_error("diagnostic V1 history failed");for(double v:*f.history)if(!std::isfinite(v))throw std::logic_error("V1 history nonfinite");++v1_history_calls;}else ++v1_history_avoided;', '++v1_history_avoided;')
a=s.index(' template<class Students> bool decision_read(');b=s.index(' template<class Students> size_t observed_count',a)
s=s[:a]+s[a:s.index('{',a)+1]+'return false;}\n'+s[b:]
a=s.index(' template<class Students> bool read(const Students&students');b=s.index('\n };',a) if '\n };' in s[a:] else -1
# This method is last in Connection and the final close is known.
end=s.index('\n }\n};',a)
s=s[:a]+s[a:s.index('{',a)+1]+'return false;'+s[end:]
assert 'f.history' not in s and 'history(q,' not in s
p.write_text(s)
