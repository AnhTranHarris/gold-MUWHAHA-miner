from pathlib import Path
D=Path(__file__).resolve().parent
s=(D.parent/'plerci_capital/stream_capital.cpp').read_text()
s=s.replace('double protect_close=0,protect_hold=0;','double protect_close=0,protect_hold=0; int hi=INT32_MIN,lo=INT32_MAX,peak_j=-1;')
needle='extern "C" void stream('
add=r'''
constexpr int F=28;
struct Node {double feature,threshold,left,right,value;};
static const Node* nodes=nullptr;static const int* roots=nullptr;static const int* ends=nullptr;static int cliff_mode=0;static bool collecting=false;
static std::vector<float> evidence;static int64_t new_count=0;
extern "C" void configure_cliff(const Node*n,const int*r,const int*e,int mode,int collect){nodes=n;roots=r;ends=e;cliff_mode=mode;collecting=collect;evidence.clear();new_count=0;}
extern "C" int evidence_rows(){return evidence.size()/(F+2);}
extern "C" const float* evidence_data(){return evidence.data();}
extern "C" int64_t cliff_actions(){return new_count;}
static double score(int head,const float*x){double v=0;for(int k=ends[head];k<ends[head+1];k++){int z=roots[k];while(nodes[z].feature>=0){auto &a=nodes[z];z=int(x[int(a.feature)]<=a.threshold?a.left:a.right);}v+=nodes[z].value;}return v;}
extern "C" double test_score(int head,const float*x){return score(head,x);}
static void feature(const Q*q,const Position&p,int j,double reserve,double buffer,int chaincode,int neg,float*x){
 int f=p.f,s=p.s,mark=cash(q,f,j,s);auto now=q[j].t; x[0]=s;x[1]=(now-q[f].t)*.001;x[2]=mark*.01;x[3]=p.hi*.01;x[4]=p.lo*.01;x[5]=(p.hi-mark)*.01;x[6]=(now-q[p.peak_j].t)*.001;x[7]=reserve;x[8]=reserve+mark*.01;x[9]=buffer;x[10]=p.phase;x[11]=(p.due-now)*.001;x[12]=(q[j].a-q[j].b)*.01;x[13]=(now-q[j-1].t)*.001;x[14]=p.gap;x[15]=chaincode;x[16]=neg*.01;x[17]=(q[j].a+q[j].b)*.005;
 const int w[]={250,1000,3000};for(int k=0;k<3;k++){int l=j;int64_t largest=0;double movement=0;while(l>0&&q[l-1].t>=now-w[k]){largest=std::max(largest,q[l].t-q[l-1].t);movement+=std::abs((q[l].a+q[l].b-q[l-1].a-q[l-1].b)*.005);--l;}double d=(q[j].a+q[j].b-q[l].a-q[l].b)*.005*(s?-1:1);x[18+3*k]=d;x[19+3*k]=largest*.001;x[20+3*k]=movement>0?d/movement:0;}
 x[27]=(now%86400000)/86400000.;
}
'''
s=s.replace(needle,add+needle)
needle='while(p.rowE<offE[i+1]&&jE[p.rowE]<j)++p.rowE;'
add=r'''
   // Observe the entire position prefix; candidate authority is restricted to one fragile position.
   if(p.peak_j<0){p.hi=p.lo=cash(q,p.f,p.f,p.s);p.peak_j=p.f;}
   if(mark>p.hi){p.hi=mark;p.peak_j=j;}p.lo=std::min(p.lo,mark);
   if((collecting||cliff_mode)&&risk&&seqRoute&&(policy&1)&&open.size()==1){
    double need=((p.s?q[j].b:q[j].a)/50.+q[j].a-q[j].b+2)/100.;double reserve=st.bal/100.-need;
    if(reserve<buffer&&reserve<=40.){int neg=0;for(int c:lastclose)neg+=std::max(0,-c);float x[F];feature(q,p,j,reserve,buffer,chaincode,neg,x);
      if(collecting){evidence.push_back(float(i));evidence.push_back(float(j));evidence.insert(evidence.end(),x,x+F);}
      bool take=false;if(cliff_mode){double u=score(0,x),b=score(1,x),g=score(2,x);take=u>0&&(cliff_mode==1?b>0:(b>0&&g>0));}
      if(take){request(p,j,now);++new_count;continue;}
    }
   }
   '''
assert s.count(needle)==1;s=s.replace(needle,add+needle)
(D/'stream_cliff.cpp').write_text(s)
