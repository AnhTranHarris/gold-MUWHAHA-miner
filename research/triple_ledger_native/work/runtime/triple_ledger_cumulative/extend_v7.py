from pathlib import Path
p=Path('aovl_native.hpp');s=p.read_text().replace('namespace hgaovl {','''extern "C" int aovl7_geometry_received(const Q*,int,float*);
namespace hgaovl {
struct V7Head{float p[14];};struct V7Out{int32_t side;float score,actual,virt;};
using V7=std::array<double,410>;using V7Fn=int(*)(const double*,const double*,const float*,double*);
''',1).replace('static_assert(sizeof(V6Row)==112);','static_assert(sizeof(V6Row)==112);\nextern "C" int aovl7_policy_received(const V6Row*,const V7Head*,const V7Head*,const V7Out*,const V7Out*,int,float*);');s=s.replace('V6 v6{};','V7 v7{};std::array<float,96> v7_final{};int64_t v7_filled=-1;V6 v6{};').replace('V6Fn v6=nullptr;','V6Fn v6=nullptr;V7Fn v7=nullptr;');i=s.index(' void bind_v6(');s=s[:i]+''' void bind_v7(V7Fn fn){if(!v6||!fn||v7||received>=0)throw std::logic_error("V7 bind");v7=fn;}
 void compute_v7(const Q*q,int d,const V5&v,const V6&z,V7&out){
  std::array<float,192> geo{};if(aovl7_geometry_received(q,d+1,geo.data())!=1||v7(v.data()+342,z.data(),geo.data(),out.data())!=1)throw std::logic_error("V7 original head binding");
  std::vector<V6Row> rows;std::vector<V7Head> narrow,broad;std::vector<V7Out> np,bp;int last=-1;
  auto add=[&](int dd,int fill,const V6&v6z,const V7&zz,const float*parent,const V4Horizon*path){V6Row r{};r.dt=q[dd].t;r.t=fill<=d?q[fill].t:r.dt;r.f=fill;r.base_side=v6z[443]>.5;for(int k=0;k<12;k++)r.p[k]=v6z[443+k];for(int k=0;k<5;k++)r.g[k]=int(v6z[455+k]);if(path&&path->h30>=0&&path->h30<=d&&r.t+32000<=q[d].t){r.valid=path->a30[11];r.y[0]=path->a30[1];r.y[1]=path->a30[6];}
   V7Head h{},b{};for(int k=0;k<14;k++){h.p[k]=zz[278+k];b.p[k]=zz[292+k];}auto o=[&](int k){return V7Out{int(parent[k*4]),parent[k*4+1],parent[k*4+2],parent[k*4+3]};};rows.push_back(r);narrow.push_back(h);broad.push_back(b);np.push_back(o(10));bp.push_back(o(8));};
  for(const auto&p:probes){if(p.fill<0||p.fill>d||p.fill==last)continue;last=p.fill;if(p.v6_filled!=p.fill||p.v7_filled!=p.fill)throw std::logic_error("V7 parent fill not received");add(p.decision,p.fill,p.v6,p.v7,p.v6_final.data(),&p.v4path);}
  std::array<float,64>parent{};std::copy(z.begin()+460,z.end(),parent.begin());add(d,d+1,z,out,parent.data(),nullptr);std::array<float,96>result{};if(!aovl7_policy_received(rows.data(),narrow.data(),broad.data(),np.data(),bp.data(),int(rows.size()),result.data()))throw std::logic_error("V7 original policy prefix");std::copy(result.begin(),result.end(),out.begin()+314);
 }
 static void v7_finalize(const Q*q,int d,int j,const V7&z,std::array<float,96>&a){if(j!=d+1)throw std::logic_error("V7 next quote");std::copy(z.begin()+314,z.end(),a.begin());if(q[j].t-q[d].t>2000)for(int k=0;k<24;k++)a[4*k]=-1;}
 bool v7_read(size_t k,int64_t c,double*x)const{if(!v7||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.decision<0||f.decision>c||!f.v5_ready)return false;std::copy(f.v7.begin(),f.v7.end(),x);return true;}
 template<class Students> bool v7_decision(const Students&ss,int r,int s,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v7_read(v[i],c,x);}
 template<class Students> bool v7_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,double*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v7_read(z.id/2,c,x);}
 bool v7_probe(size_t k,int64_t c,double*x)const{if(!v7||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.decision>c)return false;std::copy(p.v7.begin(),p.v7.end(),x);return true;}
 bool v7_final_read(size_t k,int64_t c,float*x)const{if(!v7||k>=frames.size()||c>received||c<0||!x)return false;auto&f=frames[k];if(f.v7_filled<0||f.v7_filled>c)return false;std::copy(f.v7_final.begin(),f.v7_final.end(),x);return true;}
 template<class Students> bool v7_final_decision(const Students&ss,int r,int s,int i,int64_t c,float*x)const{if(r<0||r>2||s<0||s>1||i<0)return false;auto&v=ss[r].aovl_source.sides[s].decisions;if(size_t(i)>=v.size())return false;return v7_final_read(v[i],c,x);}
 template<class Students> bool v7_final_lane(const Students&ss,int r,int s,int t,int ts,int i,int64_t c,float*x)const{if(r<0||r>2||s<0||s>1||t<-1||t>2||t==r||ts<0||ts>1||i<0)return false;auto&lane=ss[r].aovl_source.sides[s];auto&v=t<0?lane.own:lane.incoming[t][ts];if(size_t(i)>=v.size())return false;auto&z=records[v[i]];if(maturity(z,r)>=c||(t>=0&&maturity(z,t)>=c))return false;return v7_final_read(z.id/2,c,x);}
 bool v7_final_probe(size_t k,int64_t c,float*x)const{if(!v7||k>=probes.size()||c>received||c<0||!x)return false;auto&p=probes[k];if(p.v7_filled<0||p.v7_filled>c)return false;std::copy(p.v7_final.begin(),p.v7_final.end(),x);return true;}
'''+s[i:];s=s.replace('v6_pending_frames.insert(k);}', 'v6_pending_frames.insert(k);if(v7)compute_v7(q,d,f.v5,f.v6,f.v7);}').replace('if(v6)compute_v6(q,j,p.x,p.v5,p.v6);','if(v6){compute_v6(q,j,p.x,p.v5,p.v6);if(v7)compute_v7(q,j,p.v5,p.v6,p.v7);}').replace('p.v6_filled=j;}', 'p.v6_filled=j;if(v7){v7_finalize(q,p.decision,j,p.v7,p.v7_final);p.v7_filled=j;}}').replace('f.v6_filled=j;it=', 'f.v6_filled=j;if(v7){v7_finalize(q,f.decision,j,f.v7,f.v7_final);f.v7_filled=j;}it=');p.write_text(s)
p=Path('cooperative_learning.hpp');s=p.read_text();i=s.index('    bool aovl_v6_final_decision');s=s[:i]+''.join(f'    bool aovl_v7{suffix}_decision(int r,int s,int i,int64_t c,{typ}*x)const{{return source_aovl.v7{suffix}_decision(students,r,s,i,c,x);}}\n    bool aovl_v7{suffix}_lane(int r,int s,int t,int ts,int i,int64_t c,{typ}*x)const{{return source_aovl.v7{suffix}_lane(students,r,s,t,ts,i,c,x);}}\n' for suffix,typ in [('', 'double'),('_final','float')])+s[i:];p.write_text(s)
p=Path('engine_aovl.cpp');s=p.read_text();s+='''\nextern "C" int hg_aovl_v7_bind(void*p,hgaovl::V7Fn a){try{if(!p)return 0;auto&v=*static_cast<ReplayState*>(p);if(v.next!=v.start_j)return 0;v.reciprocal.aovl().bind_v7(a);return 1;}catch(...){return 0;}}\n''';
for suffix,typ in [('', 'double'),('_final','float')]:
 s+=f'''extern "C" int hg_aovl_v7{suffix}_decision(void*p,int r,int s,int i,int64_t c,{typ}*x){{try{{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v7{suffix}_decision(r,s,i,c,x);}}catch(...){{return 0;}}}}\nextern "C" int hg_aovl_v7{suffix}_lane(void*p,int r,int s,int t,int ts,int i,int64_t c,{typ}*x){{try{{return p&&static_cast<ReplayState*>(p)->reciprocal.aovl_v7{suffix}_lane(r,s,t,ts,i,c,x);}}catch(...){{return 0;}}}}\nextern "C" int hg_aovl_v7{suffix}_probe(void*p,int k,int64_t c,{typ}*x){{try{{return p&&k>=0&&static_cast<ReplayState*>(p)->reciprocal.aovl().v7{suffix}_probe(k,c,x);}}catch(...){{return 0;}}}}\n'''
p.write_text(s)
p=Path('run_native.py');s=p.read_text().replace("ENABLE_V6=MODE=='v6';", "ENABLE_V7=MODE=='v7'; ENABLE_V6=MODE in ('v6','v7');");i=s.index('lib=C.CDLL(');s=s[:i]+'''if ENABLE_V7:
 from v7_source import OriginalV7
 v7=OriginalV7(W/'original_v7');V7CB=C.CFUNCTYPE(I,P,P,P,P)
 @V7CB
 def v7_cb(raw,z,g,out):
  try:arr(out,'f8',314)[:]=v7.calculate(arr(raw,'f8',30).reshape(1,30),arr(z,'f8',524).reshape(1,524),arr(g,'f4',192).reshape(1,192))[0];return 1
  except BaseException:errors.append(traceback.format_exc());return 0

'''+s[i:];s=s.replace("if ENABLE_V6:assert B('hg_aovl_v6_bind',[P,V6CB,F])(h,v6_cb,v6.threshold)","if ENABLE_V6:assert B('hg_aovl_v6_bind',[P,V6CB,F])(h,v6_cb,v6.threshold)\n if ENABLE_V7:assert B('hg_aovl_v7_bind',[P,V7CB])(h,v7_cb)");i=s.index(" (W/(MODE+'_receipt.json'))");s=s[:i]+'''  if ENABLE_V7:
   # Reference geometry from original standalone program, all unique source rows.
   row7=np.zeros(len(allrows),dt);row7['f']=allrows['f'];row7['dt']=allrows['decision_t'];row7['t']=allrows['t'];row7.tofile(W/'v7_rows.bin');subprocess.run([str(W/'v7_geometry_original'),str(W/'v7_rows.bin'),str(W/'quotes.bin'),str(W/'v7_geometry_expected.bin')],check=True);geo7=np.fromfile(W/'v7_geometry_expected.bin','f4').reshape(-1,192)
   prev=np.zeros((len(allrows),524),'f8');prev[indices]=got;ref7=v7.calculate(raw5,prev,geo7);rd=B('hg_aovl_v7_decision',[P,I,I,I,L,P]);rl=B('hg_aovl_v7_lane',[P,I,I,I,I,I,L,P]);rp=B('hg_aovl_v7_probe',[P,I,L,P]);fd=B('hg_aovl_v7_final_decision',[P,I,I,I,L,P]);fl=B('hg_aovl_v7_final_lane',[P,I,I,I,I,I,L,P]);fp=B('hg_aovl_v7_final_probe',[P,I,L,P]);buf=np.zeros(410,'f8');fb=np.zeros(96,'f4');got7=[];idx7=[];final7=[];peer7=np.zeros((3,3),'i8');early7=0
   def get7(fn,fnf,args,k,c,fc):
    assert fn(h,*args,c,ptr(buf));assert fnf(h,*args,fc,ptr(fb));got7.append(buf.copy());final7.append(fb.copy());idx7.append(k)
   for b in range(3):
    for side in range(2):
     for i,d in enumerate(f0-1):
      assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);get7(rd,fd,(b,side,i),ix[(int(f0[k]),0,k)],int(d),int(d+1));assert not rd(h,b,side,i,int(d)-1,ptr(buf));assert not fd(h,b,side,i,int(d),ptr(fb));early7+=2
     for t in [-1,*[z for z in range(3) if z!=b]]:
      for ts in ([0] if t<0 else [0,1]):
       for i in range(lane_count(h,b,side,t,ts)):
        item=read(b,side,t,ts,i,n-1)
        if item is None:continue
        m,_=item;k=int(m[0]//2);get7(rl,fl,(b,side,t,ts,i),ix[(int(f0[k]),0,k)],n-1,n-1);assert not rl(h,b,side,t,ts,i,int(max(m[5],m[10])),ptr(buf));assert not fl(h,b,side,t,ts,i,int(max(m[5],m[10])),ptr(fb));early7+=2
        if t>=0:peer7[t,b]+=1
   for i in range(pcount(h)):
    assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
    if f<0:continue
    get7(rp,fp,(i,),ix[(f,k,-1)],n-1,f);assert not rp(h,i,d-1,ptr(buf));assert not fp(h,i,d,ptr(fb));early7+=2
   vgot=np.stack(got7);vfinal=np.stack(final7);vr=ref7[idx7];exact(vgot[:,66:258],vr[:,66:258]);np.testing.assert_allclose(vgot[:,:314],vr,rtol=1e-4,atol=3e-5);exact(vgot[:,306:310],vr[:,306:310]);assert all(peer7[t,b]>0 for t,b in edges)
   # Original router prefix comparisons; validate all admissions against the received frontier and independently replay a deterministic sample plus all long gaps.
   p7=C.CDLL(str(W/'v7_policy.so')).aovl7_policy_received;p7.argtypes=[P,P,P,P,P,I,P];p7.restype=I;selected7=vgot[:,314:].astype('f4');expfinal=selected7.copy();expiry=(allrows['t'][idx7]-allrows['decision_t'][idx7])>2000;expfinal[expiry,::4]=-1;np.testing.assert_allclose(vfinal,expfinal,rtol=1e-5,atol=1e-6);exact(vfinal[:,::4],expfinal[:,::4]);sample7=set(keys6[np.linspace(0,len(keys6)-1,32,dtype=int)])|set(keys6[(allrows['t'][keys6]-allrows['decision_t'][keys6])>2000]);count7=0;out7=np.zeros(96,'f4');out7f=out7.copy();v6fin=prev[:,460:].astype('f4');v6fin[(allrows['t']-allrows['decision_t'])>2000,::4]=-1
   u7=np.dtype([('side','<i4'),('score','<f4'),('actual','<f4'),('virt','<f4')]);
   def outpack(z):
    o=np.zeros(len(z),u7);o['side']=z[:,0];o['score']=z[:,1];o['actual']=z[:,2];o['virt']=z[:,3];return o
   for k in sorted(sample7):
    d=int(allrows['f'][k])-1;hist=unique[allrows['f'][unique]<=d];j=np.r_[hist,k];r=np.zeros(len(j),dt);r['dt']=allrows['decision_t'][j];r['t']=allrows['t'][j];r['t'][-1]=r['dt'][-1];r['f']=allrows['f'][j];r['p']=prev[j,443:455];r['g']=prev[j,455:460];r['valid']=valid5[j,1]&(r['t']+32000<=q['t'][d]);r['valid'][-1]=0;r['y']=horizon[j,:,1];r['y'][~r['valid'].astype(bool)]=0;nh=np.ascontiguousarray(ref7[j,278:292],'f4');bh=np.ascontiguousarray(ref7[j,292:306],'f4');parent=np.vstack((v6fin[hist,40:44],prev[k,500:504]));broad=np.vstack((v6fin[hist,32:36],prev[k,492:496]));pa=outpack(parent);ba=outpack(broad);assert p7(ptr(r),ptr(nh),ptr(bh),ptr(pa),ptr(ba),len(r),ptr(out7));index=idx7.index(k);np.testing.assert_allclose(selected7[index],out7,rtol=1e-4,atol=3e-5);exact(selected7[index,::4],out7[::4]);count7+=1
    if allrows['t'][k]-r['dt'][-1]>2000:
     r['t'][-1]=allrows['t'][k];pa['side'][-1]=-1;ba['side'][-1]=-1;assert p7(ptr(r),ptr(nh),ptr(bh),ptr(pa),ptr(ba),len(r),ptr(out7f));np.testing.assert_allclose(vfinal[index],out7f,rtol=1e-4,atol=3e-5);exact(vfinal[index,::4],out7f[::4])
   # Original fitting inputs, not fitting: selected modeled parent rows only; distinguish perfect and paired targets.
   fit7={}
   for name,policyid in [('narrow',10),('broad',8)]:
    k=unique[(v6fin[unique,policyid*4]>=0)&valid5[unique,1]];sides=v6fin[k,policyid*4].astype('i4');yy=horizon[k,:,1];act=yy[np.arange(len(k)),sides];other=yy[np.arange(len(k)),1-sides];good=(yy.max(1)>0)&(yy[:,0]!=yy[:,1]);fit7[name]=dict(selected_rows=len(k),buy=int((sides==0).sum()),sell=int((sides==1).sum()),positive_unique=int(good.sum()),paired_targets=len(k),fit_called=False)
    assert np.isfinite(np.column_stack(((act>0),np.arcsinh(act/100.),(other>0).astype('f4')-(act>0).astype('f4'),np.arcsinh((other-act)/100.)))).all()
   result['v7']=dict(rows=len(vgot),geometry_checks=len(vgot)*192,complete_feature_checks=len(vgot)*278,narrow_broad_head_checks=len(vgot)*28,prototype_checks=len(vgot)*8,original_policy_variants=24,distinct_variants=22,final_admission_checks=vfinal.size,independent_router_prefixes=count7,rejected_early=early7,peer_counts={f'{t}->{b}':int(peer7[t,b]) for t,b in edges},fit_contract=fit7,max_abs=float(np.max(np.abs(vgot[:,:314]-vr))),parent_stream_gradient_updates='locked',cross_month_carry='original source retained; January single-month replay only',fit_called=False);print('v7 recipient and final admission passed',flush=True);MODE='v7'
'''+s[i:];p.write_text(s)
