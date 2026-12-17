"""Focused acceptance using the same full native real-quote replay/control, V8 source and parent recipient reads.
Predecessor receipts are preserved, not represented as fresh full coordinate reruns."""
import pathlib
p=pathlib.Path(__file__).resolve().parent/'run_native.py'
s=p.read_text();a=s.index(' if ENABLE_R2:\n  r2read=');b=s.index('\nfinally:',a);s=s[:a]+''' print("focused base checks passed",flush=True)
 # Collect the exact V6/V7 native input coordinates for all decisions, peer records and independent probes.
 pcount=B('hg_aovl_r2_probe_count',[P]);pread=B('hg_aovl_r2_probe_read',[P,I,L,P,P,P,P]);pm=np.zeros(4,'i8');rr=np.zeros(234,'f4');py=np.zeros(24,'f4');pmeta=np.zeros(2,'i4');ix={(int(v['f']),int(v['kind']),int(v['id'])):i for i,v in enumerate(allrows)}
 print("focused probes initialized",flush=True)
 horizon,valid=v4.paths(q['t'],q['b'],q['a'],allrows['f']);valid5=valid.copy();seen=set();forbidden=np.ones(len(allrows),bool)
 for k,v in enumerate(allrows):
  f=int(v['f']);forbidden[k]=v['kind']==0 or f in seen
  if v['kind']>0:seen.add(f)
 valid5[forbidden]=False;unique=np.flatnonzero(~forbidden)
 dt=np.dtype([('dt','<i8'),('t','<i8'),('f','<i4'),('valid','<i4'),('sel','<i4'),('base_side','<i4'),('g','<i4',(5,)),('p','<f4',(12,)),('y','<i4',(2,))],align=True);assert dt.itemsize==112
 row7=np.zeros(len(allrows),dt);row7['f']=allrows['f'];row7['dt']=allrows['decision_t'];row7['t']=allrows['t']
 prev=np.zeros((len(allrows),524),'f8');vbuf=np.zeros(410,'f8');fbuf=np.zeros(96,'f4');vg=[];vf=[];idx7=[];b6=np.zeros(524,'f8')
 def collect(args,k,typ,c,fc):
  types={'decision':[P,I,I,I,L,P],'lane':[P,I,I,I,I,I,L,P],'probe':[P,I,L,P]}[typ]
  assert B('hg_aovl_v6_'+typ,types)(h,*args,c,ptr(b6));prev[k]=b6;assert B('hg_aovl_v7_'+typ,types)(h,*args,c,ptr(vbuf));assert B('hg_aovl_v7_final_'+typ,types)(h,*args,fc,ptr(fbuf));vg.append(vbuf.copy());vf.append(fbuf.copy());idx7.append(k)
 for b in range(3):
  for side in range(2):
   for i,d in enumerate(f0-1):
    assert dec_read(h,b,side,i,int(d),ptr(Dout),ptr(Hout),ptr(Rout));k=int(Dout[0]);collect((b,side,i),ix[(int(f0[k]),0,k)],'decision',int(d),int(d+1))
   for t in [-1,*[z for z in range(3) if z!=b]]:
    for ts in ([0] if t<0 else [0,1]):
     for i in range(lane_count(h,b,side,t,ts)):
      item=read(b,side,t,ts,i,n-1)
      if item is None:continue
      m,_=item;k=int(m[0]//2);collect((b,side,t,ts,i),ix[(int(f0[k]),0,k)],'lane',n-1,n-1)
 for i in range(pcount(h)):
  assert pread(h,i,n-1,ptr(pm),ptr(rr),ptr(py),ptr(pmeta));d,f,k,ready=map(int,pm)
  if f<0:continue
  collect((i,),ix[(f,k,-1)],'probe',n-1,f)
 print("focused collected parent records",flush=True)
 vgot=np.stack(vg);vfinal=np.stack(vf);keys6=np.array(sorted(set(idx7)));assert len(keys6)==len(allrows)
 u7=np.dtype([('side','<i4'),('score','<f4'),('actual','<f4'),('virt','<f4')])
 def outpack(z):
  o=np.zeros(len(z),u7);o['side']=z[:,0];o['score']=z[:,1];o['actual']=z[:,2];o['virt']=z[:,3];return o
 from verify_v8 import verify
 result['v8']=verify(globals(),locals());result['stage']='v8';result['predecessor_coordinate_receipts']='V1–V7 preserved; focused V8 run repeats native control and V1/R1 checks, not the entire earlier coordinate suite';(W/'v8_receipt.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result,indent=2))
'''+s[b:];exec(compile(s,str(p),'exec'))
