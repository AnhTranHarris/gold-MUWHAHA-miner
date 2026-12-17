"""Export the 17 frozen logistic heads as a standalone C++17 entry-routing component."""
from pathlib import Path
import joblib,numpy as np,json,subprocess
O=Path(__file__).parent;heads=joblib.load(O/'fusion_models.joblib');direc=joblib.load(O/'competing_heads.joblib');names=['p15','p30','late','late50','late100','end15','end30'];models=[heads[s,k] for s in range(2) for k in names]+[direc[k] for k in ['15','30','late']]
coeff=[];bias=[]
for m in models:
 sc,lr=m.steps[0][1],m.steps[1][1];w=lr.coef_[0]/sc.scale_;b=lr.intercept_[0]-np.dot(w,sc.mean_);coeff.append(w);bias.append(b)
coeff=np.asarray(coeff);bias=np.asarray(bias);assert coeff.shape==(17,131)
# threshold chosen from May, not June–September.
s=json.loads((O/'competing_selection.json').read_text());th=s['thresholds']['Competing_opportunity']['0.25'];assert s['may_selected']=='Competing_opportunity'
fmt=lambda x:format(float(x),'.17g');array=lambda x:'{'+','.join(map(fmt,x))+'}'
h='''#pragma once
#include <array>
#include <algorithm>
#include <cmath>
namespace aovl30 {
// Feature order is defined by entry_whatif.py:get(). Input must be the verified 131 causal features.
// Output is a score and proposal only. Broker order execution, holding, and account risk are not implemented.
struct Decision {int side; double score; double sell_direction_probability; bool propose;};
inline double sigmoid(double x) { x=std::clamp(x,-60.,60.);return 1./(1.+std::exp(-x)); }
'''
h+='inline constexpr double weights[17][131]={\n'+',\n'.join(array(x) for x in coeff)+'};\ninline constexpr double intercept[17]='+array(bias)+';\ninline constexpr double threshold='+fmt(th)+';\n'
h+='''inline Decision decide(const std::array<float,131>& x) {
 double p[17];for(int j=0;j<17;++j){double v=intercept[j];for(int k=0;k<131;++k)v+=weights[j][k]*x[k];p[j]=sigmoid(v);}
 const double dir=.2*p[14]+.3*p[15]+.5*p[16];const int side=dir>.5?1:0, k=side*7;
 const double score=.15*p[k]+.25*p[k+2]+.35*p[k+3]+.25*p[k+4];
 return {side,score,dir,score>=threshold};
}
} // namespace aovl30
''';(O/'router.hpp').write_text(h)
(O/'router_test.cpp').write_text('''#include "router.hpp"
#include <iostream>
#include <iomanip>
int main(){std::array<float,131> x{};std::cout<<std::setprecision(17);while(std::cin.read(reinterpret_cast<char*>(x.data()),sizeof(x))){auto d=aovl30::decide(x);std::cout<<d.side<<","<<d.score<<","<<d.sell_direction_probability<<","<<d.propose<<"\\n";}}''')
rng=np.random.default_rng(9012);x=np.concatenate([np.load(f'/tmp/aovl4/{m}.npz')['x'][rng.choice(len(np.load(f'/tmp/aovl4/{m}.npz')['x']),200,False)] for m in range(1,10)]).astype('f4');subprocess.run(['g++','-O3','-std=c++17',str(O/'router_test.cpp'),'-o','/tmp/aovl4/router_test'],check=True);result=subprocess.run(['/tmp/aovl4/router_test'],input=x.tobytes(),stdout=subprocess.PIPE,check=True);a=np.array([[float(k) for k in l.split(',')] for l in result.stdout.decode().splitlines()]);p=np.column_stack([m.predict_proba(x)[:,1] for m in models]);d=.2*p[:,14]+.3*p[:,15]+.5*p[:,16];side=(d>.5).astype(int);k=side*7;rr=np.arange(len(x));score=.15*p[rr,k]+.25*p[rr,k+2]+.35*p[rr,k+3]+.25*p[rr,k+4];assert np.array_equal(side,a[:,0]);assert np.array_equal(score>=th,a[:,3]);assert np.allclose(score,a[:,1],rtol=1e-5,atol=1e-6);assert np.allclose(d,a[:,2],rtol=1e-5,atol=1e-6)
(O/'cpp_router_qa.json').write_text(json.dumps({'rows':len(x),'matching_direction':len(x),'matching_propose':len(x),'max_score_error':float(abs(score-a[:,1]).max()),'max_direction_probability_error':float(abs(d-a[:,2]).max()),'note':'Parity for frozen fusion router only, not complete feature generation or broker runtime.'},indent=2));print((O/'cpp_router_qa.json').read_text())
