from contextual import *
import subprocess
SCT=np.dtype([('t','<i8'),('fill','<i8'),('mask','<i4'),('p','<f4',(4,)),('orig','<f4',(5,)),('parent','<f4'),('pside','<i4')]);SCREEN=.045

def run(m):
 c=Context(m);b=c.b;v=b['p'][:,:4].max(1);ix=np.flatnonzero(((v>=SCREEN)&((b['mask']&3)>0))|((b['mask']&4)>0));orig=b['p'][ix];out=np.zeros(len(ix),dtype=SCT);out['t']=b['t'][ix];out['fill']=b['fill'][ix];out['mask']=b['mask'][ix];out['orig']=orig
 # Native models only for screened candidates. All parent decisions are always retained.
 fpath=W/f'ctxfeat{m:02}.bin';raw=W/f'ctxscore{m:02}.bin'
 with open(fpath,'wb') as f:
  for lo in range(0,len(ix),100000):c.x(ix[lo:lo+100000]).tofile(f)
 with open(fpath,'rb') as f,open(raw,'wb') as g:subprocess.run([str(W/'context_score'),str(R/'context_joint.txt'),str(R/'context_novel.txt')],stdin=f,stdout=g,check=True)
 p=np.fromfile(raw,dtype='f4').reshape(-1,4);assert len(p)==len(ix);out['p']=p
 model=lgb.Booster(model_file=str(R/'context_parent.lgb'));q=c.x(c.ix);j=np.searchsorted(ix,c.ix);assert np.array_equal(ix[j],c.ix);out['parent'][j]=model.predict(np.column_stack([q,c.pd,np.eye(6,dtype='f4')[c.auth]]).astype('f4'),num_threads=2);out['pside'][j]=c.pd
 # independent native vs Python on held-out sample, and past-only feature invariance when querying prefix.
 ii=np.arange(0,len(ix),max(1,len(ix)//2000));xx=c.x(ix[ii]);a=lgb.Booster(model_file=str(R/'context_joint.lgb')).predict(xx,num_threads=2)[:,1:];z=lgb.Booster(model_file=str(R/'context_novel.lgb')).predict(xx,num_threads=2)[:,1:];err=max(float(np.max(np.abs(a-p[ii,:2]))),float(np.max(np.abs(z-p[ii,2:]))));assert err<1e-6
 assert np.array_equal(c.x(ix[:min(len(ix),1000)]),c.x(ix[:min(len(ix),1001)])[:min(len(ix),1000)])
 ref,leg=target(m);screen=timing(out['fill'][(out['mask']&3)>0],ref[:,2]);receipt=dict(month=m,scored=len(ix),all_events=len(b),screen_timing_ceiling=int(screen),ledger=len(ref),parent=len(j),parity_rows=len(ii),max_abs_error=err);(R/f'context_qa_{m:02}.json').write_text(json.dumps(receipt,indent=2));out.tofile(W/f'selective{m:02}.bin');fpath.unlink();raw.unlink();print(receipt,flush=True)
if __name__=='__main__':
 import sys
 run(int(sys.argv[1]))
