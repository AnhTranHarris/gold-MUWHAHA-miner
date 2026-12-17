from pathlib import Path
D=Path(__file__).resolve().parent
s=(D.parent/'plerci_episode/stream_episode.cpp').read_text()
def once(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
once('int hi=INT32_MIN,lo=INT32_MAX,peak_j=-1,cliff_shadow=-1;','int hi=INT32_MIN,lo=INT32_MAX,peak_j=-1,cliff_shadow=-1; unsigned seen=0; int prev_mark=0; bool prev_valid=false, override_seen=false; int64_t block_until=-1;')
once('extern "C" int64_t episode_blocks(){return episode_blocked;}','''extern "C" int64_t episode_blocks(){return episode_blocked;}
constexpr int RF=45;
using ReleaseCallback=int(*)(const double*,int,int);
static ReleaseCallback release_cb=nullptr; static int ri=-1,rj=-1,ra=-1, rcollect=0, rmax=0, rchanged=0;
static std::vector<double> release_trace;
extern "C" void configure_release(int i,int j,int a,int collect,int max_changes,ReleaseCallback cb){ri=i;rj=j;ra=a;rcollect=collect;rmax=max_changes;release_cb=cb;rchanged=0;release_trace.clear();}
extern "C" int release_rows(){return release_trace.size()/(RF+3);}
extern "C" const double* release_data(){return release_trace.data();}
extern "C" int release_changes(){return rchanged;}
''')
once('if((collecting||cliff_mode)&&risk&&seqRoute&&(policy&1)&&open.size()==1){','if((collecting||cliff_mode||rcollect||release_cb||ri>=0)&&risk&&seqRoute&&(policy&1)&&open.size()==1){')
# restructure original authority block, keeping original take and latch logic exactly
start=s.index('      bool take=false;if(cliff_mode)');end=s.index('      if(take){request(p,j,now);++new_count;continue;}',start)
print(s[start:end])
s=s[:start]+'''      bool take=false; int role=p.hi>0; double u=0,b=0,g=0; bool blocked_now=false;
      if(cliff_mode){u=score(0,x);b=score(1,x);g=score(2,x);take=u>0&&(cliff_mode==1?b>0:(b>0&&g>0));}
      if(cliff_mode>=5){u+=adapt_cliff(ca[p.s],role,reserve,x[2],x[1],now)-adapt_cliff(cc[p.s],role,reserve,x[2],x[1],now);take=u>0&&b>0&&g>0;
       if(take&&cliff_mode>=6){blocked_now=(protection_floor>=0&&st.bal<protection_floor)||(cliff_mode>=7&&episode_debt>0.);if(blocked_now){take=false;++episode_blocked;}}
      }
      // Candidate menu: first age landmarks, first peak giveback crossings, first positive-to-negative transition.
      // These are observation events, never fixed stop commands. No future labels or stress delay are features.
      if(rcollect||release_cb||ri>=0){
       unsigned mask=0;int age=int(now-q[p.f].t);const int ages[]={500,1000,3000,7000,14000,20000};for(int k=0;k<6;k++)if(age>=ages[k])mask|=1u<<k;
       const int dd[]={25,50,100};for(int k=0;k<3;k++)if(p.hi>0&&p.hi-mark>=dd[k])mask|=1u<<(6+k);
       if(role&&mark<0)mask|=1u<<9;if(mark<0)mask|=1u<<10;
       unsigned fresh=mask&~p.seen;p.seen|=mask;int ev=fresh?__builtin_ctz(fresh):-1;
       bool inherited=take;
       // Never release during the inherited recovery latch; protect the capital-recovery state.
       bool latch=(protection_floor>=0&&st.bal<protection_floor)||(cliff_mode>=7&&episode_debt>0.);
       if(now<p.block_until)take=false;
       if((inherited||fresh)&&now>=p.block_until&&!p.override_seen&&!latch){
        double v[RF];for(int k=0;k<F;k++)v[k]=x[k];
        v[28]=u;v[29]=b;v[30]=g;v[31]=st.bal/100.;v[32]=st.min_eq/100.;v[33]=st.max_dd/100.;v[34]=double(now-q[start_j].t)*.001;v[35]=new_count;v[36]=cliff_actual_count;v[37]=cliff_correct_count;v[38]=lastclose[(chainpos+2)%3]/100.;v[39]=lastclose[(chainpos+1)%3]/100.;v[40]=episode_blocked;
        v[41]=inherited;v[42]=ev;v[43]=cliff_mode!=0;v[44]=rchanged;
        if(rcollect){release_trace.push_back(i);release_trace.push_back(j);release_trace.push_back(inherited);release_trace.insert(release_trace.end(),v,v+RF);}
        int act=-1;if(rchanged<rmax){if(i==ri&&j==rj)act=ra;else if(release_cb)act=release_cb(v,RF,rchanged);}
        // 0 = baseline, 1 = release close, 2 = veto this discretionary exit for this position.
        if(act==1&&!inherited){take=true;p.override_seen=true;++rchanged;}
        if(act==2&&inherited){take=false;p.override_seen=true;p.block_until=std::numeric_limits<int64_t>::max();++rchanged;}
       }
      }
      if(take&&cliff_mode>=5){CliffShadow v{p.f,p.s,role,j,reserve,x[2],x[1],std::min(p.due,q[p.f].t+CUT),q[p.f].t+MAXAGE};p.cliff_shadow=cs.size();cs.push_back(v);active_cs.push_back(p.cliff_shadow);}
''' +s[end:]
# prevent inherited take after veto when block_until active; latch unchanged
(D/'stream_release.cpp').write_text(s)
