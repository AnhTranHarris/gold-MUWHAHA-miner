"""Reproduce the complete February original fit/calibration input contracts.
The source functions expose arguments only; no model solve/fit is executed.
"""
import os,json
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
import numpy as np,pandas as pd
from h04_pretraining import H04Source,D as D4,W,SCHEDULES
from h05_pretraining import H05Source,D as D5
from h06_pretraining import H06Source,D as D6
raw=W.parent/'tl_range05_scratch/raw/month02.bin'
def trim(d,keys):return {k:v for k,v in d.items() if k not in keys}
def comp(a,b):pd.testing.assert_frame_equal(b[a.columns].reset_index(drop=True),a.reset_index(drop=True),check_dtype=False,rtol=1e-10,atol=1e-8)
def run_h04():
 s=H04Source(raw,2);jobs=[]
 for j in s.original_fit_inputs(3):
  assert j['x'].shape==(j['rows'],40 if j['family']=='economic' else 36) and len(j['y'])==j['rows'] and not j['x'].flags.writeable;jobs.append(trim(j,('x','y','risk','reg','fill')))
 a=pd.read_csv(D4/'fit_3.csv');comp(a,pd.DataFrame([j for j in jobs if j['family']=='economic']));assert sum(j['rows'] for j in jobs if j['family']=='micro')==json.loads((D4/'micro_completed_3.json').read_text())['fit_action_rows']
 cal=[trim(j,('days','daily')) for j in s.original_calibration_inputs(3)]
 for family,file in [('economic','cal_3.csv'),('micro','micro_cal_3.csv')]:
  a=pd.read_csv(D4/file).drop(columns='month');b=pd.DataFrame([j for j in cal if j['family']==family]);comp(a,b.rename(columns={'common':'n','delta_cents':'delta'}) if family=='micro' else b)
 assert len(jobs)==276 and len(cal)==54;return jobs,cal

def run_h05():
 s=H05Source(raw,2);jobs=[];cal=[]
 for origin in SCHEDULES:
  for j in s.original_fit_inputs(origin,3):
   assert j['x'].shape==(j['rows'],32 if j['family']=='entry' else 44) and len(j['y'])==j['rows'] and not j['x'].flags.writeable;jobs.append(trim(j,('x','y','reg','fill','event')))
  cal.extend(trim(j,('daily',)) for j in s.original_calibration_inputs(origin,3))
 comp(pd.read_csv(D5/'fit_3.csv'),pd.DataFrame([j for j in jobs if j['family']=='event']).rename(columns={'schedule':'config','rows':'samples'}));comp(pd.read_csv(D5/'cal_3.csv'),pd.DataFrame(cal));assert len(jobs)==60 and len(cal)==99;return jobs,cal

def run_h06():
 s=H06Source(raw,2);jobs=[];cal=[]
 for origin in SCHEDULES:
  for j in s.original_fit_inputs(origin,3):
   assert j['x'].shape==(j['rows'],len(j['columns'])) and len(j['y'])==j['rows'] and not j['x'].flags.writeable;jobs.append(trim(j,('x','y','reg','fill','event','columns')))
  cal.extend(trim(j,('daily',)) for j in s.original_calibration_inputs(origin,3))
 comp(pd.read_csv(D6/'fit_3.csv'),pd.DataFrame(jobs).drop_duplicates(['schedule','model','group']).rename(columns={'schedule':'config','sampled':'n'}));comp(pd.read_csv(D6/'cal_3.csv'),pd.DataFrame(cal));assert len(jobs)==378 and len(cal)==108;return jobs,cal

if __name__=='__main__':
 for fn in (run_h04,run_h05,run_h06):
  jobs,cal=fn();print(fn.__name__,len(jobs),'original fit-input jobs',len(cal),'original calibration rows; no fit',flush=True)
