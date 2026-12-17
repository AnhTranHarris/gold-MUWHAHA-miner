import os,sys,importlib.util,ctypes as C,pathlib,hashlib,json
# import local H06 research despite its import of H04's module named research
D=pathlib.Path(__file__).resolve().parent;spec=importlib.util.spec_from_file_location('h06_research',D/'research.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
import numpy as np,pandas as pd
lib=C.CDLL(str(D/'memory.so'));P=C.c_void_p;I=C.c_int;lib.runmem.argtypes=[P,I,P,P,P,I,P,P,P,P,P,P];ptr=h.ptr

def mem(q,f,s,r,d):
 x,o,y,g=d;out=np.zeros((len(f),3),'i2');qa=np.zeros(7,'i8');lib.runmem(ptr(q),len(q),ptr(f),ptr(s),ptr(r),len(f),ptr(x),ptr(o),ptr(y),ptr(g),ptr(out),ptr(qa));return out,qa

def run(m):
 q=h.old.raw(m);e=h.lib.make(ptr(q),len(q));gap=h.old.gaps(q);rows=[];save={};qa=[]
 for c in h.CFG:
  _,f,s,r=h.old.read(m,c);d=h.scan(e,f,s,r);out,cnt=mem(q,f,s,r,d);cut=int(f[len(f)//2]);nn=np.searchsorted(f,cut);ep=h.lib.make(ptr(q[:cut]),cut);short=h.scan(ep,f[:nn],s[:nn],r[:nn]);h.lib.destroy(ep);sh,_=mem(q[:cut],f[:nn],s[:nn],r[:nn],short);del short
  # Both full and prefix decisions observable before cutoff must agree, with baseline shadow requests treated identically.
  observed=(out[:nn]>0)&(f[:nn,None]+out[:nn]<cut);assert np.array_equal(sh[observed],out[:nn][observed]);seen=(sh>0)&(f[:nn,None]+sh<cut);assert np.array_equal(sh[seen],out[:nn][seen]);qa.append((c,*cnt,int(observed.sum()+seen.sum())))
  v,bk,_=h.old.grade(q,gap,f,s,r);vs,bs,_=h.old.grade(q,gap,f,s,r,None,250)
  for j,name in enumerate(['actual_own','perfect_context','dual_context']):
   rq=out[:,j];w,kk,_=h.old.grade(q,gap,f,s,rq);ws,ks,_=h.old.grade(q,gap,f,s,rq,None,250)
   for side in [-1,0,1]:
    z=np.ones(len(f),bool) if side<0 else s==side;common=z&bk&kk;sc=z&bs&ks;known=z&kk;rows.append(dict(month=m,config=c,policy=name,side=side,n=int(z.sum()),known=int(known.sum()),wins=int((known&(w>0)).sum()),net=int(w[known].sum()),common=int(common.sum()),delta=int((w[common]-v[common]).sum()),new_unknown=int((z&bk&~kk).sum()),new_known=int((z&~bk&kk).sum()),loss2=int((known&(w<=-200)).sum()),loss5=int((known&(w<=-500)).sum()),harvest=int((z&(rq!=r)).sum()),runner=0,stress_delta=int((ws[sc]-vs[sc]).sum()),stress_known=int((z&ks).sum()),stress_net=int(ws[z&ks].sum())))
   save[c+'__'+name]=rq.copy()
  del d;print(m,c,cnt,flush=True)
 h.lib.destroy(e);np.savez_compressed(D/f'memory_decisions_{m}.npz',**save);pd.DataFrame(rows).to_csv(D/f'memory_{m}.csv',index=False);pd.DataFrame(qa,columns=['config','perfect_updates','actual0_updates','actual1_updates','actual2_updates','actual_requests','perfect_requests','dual_requests','prefix_checks']).to_csv(D/f'memory_qa_{m}.csv',index=False);names=[f'memory_decisions_{m}.npz',f'memory_{m}.csv',f'memory_qa_{m}.csv'];(D/f'memory_completed_{m}.json').write_text(json.dumps({a:hashlib.file_digest(open(D/a,'rb'),'sha256').hexdigest() for a in names},indent=2))
if __name__=='__main__':run(int(sys.argv[1]))
