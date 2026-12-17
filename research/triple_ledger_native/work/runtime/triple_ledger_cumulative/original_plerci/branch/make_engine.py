"""Add proposal-local branch authority; all inherited models and execution code unchanged."""
from pathlib import Path
D=Path(__file__).resolve().parent;src=D.parent/'plerci_episode'/'stream_episode.cpp';s=src.read_text()
def once(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
once('int hi=INT32_MIN,lo=INT32_MAX,peak_j=-1,cliff_shadow=-1;','int hi=INT32_MIN,lo=INT32_MAX,peak_j=-1,cliff_shadow=-1; bool action_seen=false; int64_t action_block_until=-1;')
once('extern "C" int64_t episode_blocks(){return episode_blocked;}','''extern "C" int64_t episode_blocks(){return episode_blocked;}
constexpr int AF=41; // 28 original features + 13 causal scores/account state
using PolicyCallback=int(*)(const double*,int,int);
static PolicyCallback action_callback=nullptr;static int action_choices[2]={0,0};static std::vector<double> action_trace;static int action_n=0;
extern "C" void configure_action(int a,int b,PolicyCallback cb){action_choices[0]=a;action_choices[1]=b;action_callback=cb;action_trace.clear();action_n=0;}
extern "C" int action_rows(){return action_trace.size()/(AF+4);}
extern "C" const double* action_data(){return action_trace.data();}
''')
once('       if(take){CliffShadow v{p.f,p.s,role,j,reserve,x[2],x[1],std::min(p.due,q[p.f].t+CUT),q[p.f].t+MAXAGE};', '''       // Only intercept eligible discretionary proposals, never inherited hard exit, stopout, watchdog or other profit controls.
       if(take && now<p.action_block_until)take=false;
       if(take && !p.action_seen){
        p.action_seen=true;
        if(action_n<2){
         double v[AF];for(int k=0;k<F;k++)v[k]=x[k];
         v[28]=u;v[29]=score(1,x);v[30]=score(2,x);v[31]=st.bal/100.;v[32]=st.min_eq/100.;v[33]=st.max_dd/100.;v[34]=double(now-q[start_j].t)*.001;v[35]=new_count;v[36]=cliff_actual_count;v[37]=cliff_correct_count;v[38]=lastclose[(chainpos+2)%3]/100.;v[39]=lastclose[(chainpos+1)%3]/100.;v[40]=episode_blocked;
         int a=action_callback?action_callback(v,AF,action_n):action_choices[action_n];if(a<0||a>2)a=0;
         action_trace.push_back(p.i);action_trace.push_back(j);action_trace.push_back(action_n);action_trace.push_back(a);action_trace.insert(action_trace.end(),v,v+AF);++action_n;
         if(a){p.action_block_until=a==1?now+1000:std::numeric_limits<int64_t>::max();take=false;}
        }
       }
       if(take){CliffShadow v{p.f,p.s,role,j,reserve,x[2],x[1],std::min(p.due,q[p.f].t+CUT),q[p.f].t+MAXAGE};''')
(D/'stream_action.cpp').write_text(s)
