"""LN20–25 native journal learners using unchanged source samplers.
Entry labels are book-owned; auxiliary targets are independent source-clock
market probes, NOT actual position P&L. Original model fitting stays disabled.
"""
from pathlib import Path
import tempfile,ast
import numpy as np
from ln17_25_connection import W,O,quotes,run,AUXD,MICROD,HZ
from ln17_19_journal_learning import nearest
from ln26_28_native_population import window

S20=O/'LN20_LN22';S23=O/'LN23_LN25'
INNOV=np.dtype([('t','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('x','<f4',(58,)),('base','<f4',(2,))])
TRAJ=np.dtype([('t','<i8'),('fill','<i8'),('y','<i4'),('w','<i4'),('x','<f4',(198,))])

class LN2025JournalLearning:
    def __init__(self,journal,lane_map):
        self.j=journal;self.q=journal.q;self.routes={ast.literal_eval(x['key']):tuple(x['teacher']) for x in lane_map};self.books={};self.fit_called=False
    def label(self,b,a,positive_weight,negative_weight):
        ref=self.j.references(b);t=a['t'];f=a['fill'];k=nearest(ref,f);y=np.zeros(len(a),'i4');hit=(k>=0)&(abs(ref[k,2]-f)<=1000) if len(ref) else np.zeros(len(a),bool)
        y[hit]=np.where(ref[k[hit],4]>0,1,2)
        assert np.array_equal(a['y'],y) and np.array_equal(a['w'],np.where(y>0,positive_weight,negative_weight))
        known,ready=window(self.j,b,f-1000,f+1000);known&=(t<f)&np.isfinite(a['x']).all(1)
        return {'rows':a,'known':known,'maturity_ms':ready}
    def connect(self):
        counts={}
        with tempfile.TemporaryDirectory(dir=W.parent) as tmp:
            root=Path(tmp);qfile=root/'q.gz';quotes(self.q,qfile)
            for b in range(3):
                ref=self.j.references(b);p=root/f'book{b}.txt';np.savetxt(p,ref[:,:5],fmt='%d')
                a=run('ln20_original_teacher',[qfile,'train',p],AUXD) if len(ref) else np.empty(0,AUXD)
                m=run('ln21_recipient_tap',[qfile,'train',p],MICROD) if len(ref) else np.empty(0,MICROD)
                tr=run('ln23_24_recipient_tap',[qfile,'train',p],TRAJ) if len(ref) else np.empty(0,TRAJ)
                for k in ('t','fill','y','w','x'):assert np.array_equal(a[k],m[k]),k
                self.books[b]={'aux':self.label(b,a,16,256),'micro':self.label(b,m,16,256),'trajectory':self.label(b,tr,8,128)}
                # Preserve raw market-probe validity from original scanners; only
                # expose each probe when its own observation horizon has matured.
                self.books[b]['aux']['probe_ready_ms']=a['fill'][:,None]+HZ[None,:]
                self.books[b]['micro']['probe_ready_ms']=m['fill']
                counts[str(b)]={k:{'positive':int((v['known']&(v['rows']['y']>0)).sum()),'negative':int((v['known']&(v['rows']['y']==0)).sum()),'sampled':len(v['rows'])} for k,v in self.books[b].items()}
        return dict(books=counts,recipient_origins=len(self.routes),recipient_lanes=len({k[0] for k in self.routes}),fit_called=False,full_native_population_qualified=False,raw_probe_targets_not_actual_cash=True)
    def read(self,key,kind,cutoff):
        b,s=self.routes[key];p=self.books[b][kind];ok=p['known']&(p['maturity_ms']<cutoff);a=p['rows'][ok].copy()
        if kind=='aux':a['aux'][~((a['aux'][:,:,0]>0)&(p['probe_ready_ms'][ok]<cutoff))]=0
        if kind=='micro':a['target'][~((a['target'][:,0]>0)&(p['probe_ready_ms'][ok]<cutoff))]=0
        # The original source calls the first field decision in LN20–22 Python.
        if kind in ('aux','micro'):a.dtype=np.dtype([('decision',a.dtype['t']),*a.dtype.descr[1:]])
        return a
    def prepare_fold(self,key,n,month,*,frontier):
        b,s=self.routes[key];out={}
        def put(name,script,inputs,months,**extra):
            out[name]=dict(recipient=key,book=b,source_script=script,argv=(name,),inputs=inputs,required_months=months,fit_ready=False,requires_isolated_book_side_workspace=True,**extra)
        if n in (20,21,22) and month in (1,2,3,4,5):
            a=self.read(key,'aux',frontier);m=self.read(key,'micro',frontier)
            for k in ('decision','fill','y','w','x'):assert np.array_equal(a[k],m[k]),k
            inputs={f'train{month:02}.bin':a,f'micro{month:02}.bin':m}
            if n==20 and month<=4:
                for name in ('control_aux','frozen_aux','joint_aux'):put(name,S20/'fit_aux.py',inputs,(1,2,3,4),requires_book_prior=('frozen_aux.npz',) if name=='joint_aux' else ())
            if n==21 and month<=4:
                for name in ('micro_control','micro_supervised'):put(name,S20/'fit_micro.py',inputs,(1,2,3,4),requires_book_prior=('control_aux.npz',))
            if n==22 and month<=2:
                put('forecast',S20/'fit_forecast.py',inputs,(1,2));out['forecast']['argv']=()
        if n in (23,24,25) and month in (1,2,3,4,5):
            a=self.read(key,'trajectory',frontier);inputs={f'train{month:02}.bin':a}
            if n==23:
                for name in ('control','proto','contrast','teacher','hard'):
                    if name=='teacher' and month in (3,4):continue
                    put(name,S23/'fit.py',inputs,(1,2) if name=='teacher' else (1,2,3,4),required_reference_qa_month=5,requires_book_prior=('teacher.pt',) if name=='hard' else (),purpose='reference_QA' if month==5 else 'fit_input')
            if n==24:
                for name in ('aligned','elastic'):put(name,S23/'fit.py',inputs,(1,2,3,4),required_reference_qa_month=5,purpose='reference_QA' if month==5 else 'fit_input')
            if n==25 and month in (3,4):
                put('phase_context',S23/'context.py',inputs,(3,4),requires_book_prior=('teacher.pt',),requires_may_proto_scores=True);out['phase_context']['argv']=('5',)
        return out
    def prepare_innovation(self,key,month,*,bank_paths,bank_months,frontier,reference_only=False):
        """Original LN22 scanner consumes prior state, not guessed forecasts.
        Frozen archived bank is allowed for labeled diagnostic only; future
        independent banks must carry their original month identity.
        """
        if month not in (3,4) and not reference_only:return {}
        expected={'control_aux':(1,2,3,4),'micro_supervised':(1,2,3,4),'forecast':(1,2)}
        if set(bank_paths)!=set(expected) or any(tuple(bank_months[k])!=v for k,v in expected.items()):raise ValueError('original bank periods required')
        paths=[Path(bank_paths[k]) for k in expected]
        if not all(p.is_file() for p in paths):raise FileNotFoundError('original dependent model file missing')
        if not reference_only and any(p.resolve().is_relative_to(S20.resolve()) for p in paths):raise ValueError('frozen source models cannot serve as new independent banks')
        b,s=self.routes[key];ref=self.j.references(b)
        with tempfile.TemporaryDirectory(dir=W.parent) as tmp:
            root=Path(tmp);qfile=root/'q.gz';quotes(self.q,qfile);p=root/'target.txt';np.savetxt(p,ref[:,:5],fmt='%d')
            a=run('ln22_recipient_tap',[qfile,'train',*paths,p],INNOV) if len(ref) else np.empty(0,INNOV)
        d=self.label(b,a,16,256);ok=d['known']&(d['maturity_ms']<frontier);a=a[ok].copy();a.dtype=np.dtype([('decision',a.dtype['t']),*a.dtype.descr[1:]])
        return {n:dict(recipient=key,book=b,source_script=S20/'fit_innov.py',argv=(n,),inputs={f'innov{month:02}.bin':a},required_months=(3,4),fit_ready=False,reference_only=reference_only) for n in ('forecast_control','innovation')}

    def prepare_calibration(self,key,n,month,*,decision,fill,scores,independent_bank,frontier):
        """Prepare original May score and target file layout. No grade search run."""
        if month!=5 or not independent_bank:raise ValueError('original May and independent book bank required')
        b,_=self.routes[key]
        cfg={20:(S20/'grade_aux.py','score05.bin',('control_aux','frozen_aux','joint_aux')),
             21:(S20/'grade_aux.py','score05.bin',('control_aux','micro_control','micro_supervised')),
             22:(S20/'grade_innov.py','innov_score05.bin',('micro_supervised','forecast_control','innovation')),
             23:(S23/'grade.py','score05.bin',('control','proto','contrast','hard')),
             24:(S23/'grade.py','score05elastic.bin',('aligned','elastic')),
             25:(S23/'context.py','score05.bin',('control','proto','contrast','hard'))}
        script,filename,names=cfg[n];t=np.asarray(decision,'i8');f=np.asarray(fill,'i8');p=np.asarray(scores,'f4')
        if p.shape!=(len(f),2*len(names)) or len(t)!=len(f) or np.any(t>=f) or np.any(f>=frontier) or np.any(np.diff(f)<0) or not np.isfinite(p).all():raise ValueError('invalid May score input')
        if np.any(p<0) or np.any(p.reshape(-1,len(names),2).sum(2)>1.000001):raise ValueError('invalid probability input')
        fields=('decision','t') if n<=22 else ('t','fill');a=np.empty(len(f),np.dtype([(fields[0],'<i8'),(fields[1],'<i8'),('p','<f4',(2*len(names),))]));a[fields[0]]=t;a[fields[1]]=f;a['p']=p
        argv=('5',*names) if n<=22 else (('5',','.join(names),'elastic') if n==24 else ('5',','.join(names)) if n==23 else ('5',))
        ref=self.j.references(b);return dict(recipient=key,source_script=script,argv=argv,score_filename=filename,score_rows=a,target_filename='target_05.txt' if n<=22 else 'prior/target_05.txt',targets=ref[ref[:,5]<frontier,:5],requires_complete_may_population=True,requires_book_prior=('teacher.pt',) if n==25 else (),fit_ready=False)
