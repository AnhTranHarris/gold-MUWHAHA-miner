"""Calendar-shifted predecessor routing fixtures; no market replay claim and no fitting."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np, json, calendar, subprocess
from pathlib import Path
from v13_source import OriginalV13
from v16_source import OriginalV16
from v15_source import D
W=Path(__file__).resolve().parent;os.chdir(W)
v=OriginalV16();v13=OriginalV13();a13=np.fromfile('v13_expected.rows',D);g13=np.fromfile('v13_expected.feat','f4').reshape(-1,52);q=np.fromfile('quotes.bin',dtype=[('t','i8'),('b','i4'),('a','i4')]);live=dict(np.load('v16_live_capture.npz'));arch=dict(np.load('v16_archive_union_fixture.npz'));assert np.array_equal(live['f'],arch['f']);dif=live['p']!=arch['p'];diffs=[dict(fill=int(live['f'][i]),native=live['p'][i].tolist(),archived=arch['p'][i].tolist(),native_mask=live['mask'][i].tolist(),archived_mask=arch['mask'][i].tolist()) for i in np.flatnonzero(dif.any(1))];Path('v16_native_vs_archive_receipt.json').write_text(json.dumps(dict(identities=len(live['f']),exact_identity_match=True,side_difference_records=len(diffs),side_difference_counts=dif.sum(0).tolist(),details=diffs,scope='Unresolved inherited native R64/R61 parent-side differences; do not substitute historical sides in native mode.'),indent=2)+'\n')
counts=np.zeros((9,2),'i8');rec=[];first=lambda m:calendar.timegm((2026,m,1,0,0,0))*1000
for m in range(1,10):
 p0=np.load(f'v13_parent_fixture_{m}.npz');order=np.argsort(p0['d']);pp=np.full((len(a13),2),-1,'i4');pp[a13['pop']!=2]=p0['p'][order];assert np.array_equal(p0['d'][order],a13['f'][a13['pop']!=2]-1)
 a3=a13.copy();shift=first(m)-first(1);a3['dt']+=shift;a3['t']+=shift;z3=v13.static(m,a3['pop'],a3['mask'],g13);o3=v13.batch(m,a3,pp,z3);p15=dict(np.load(f'v15_parent_fixture_{m}.npz'));d=p15['d']-(m-1)*len(q);p=p15['p'];o=p15['o'];f=d+1;assert np.array_equal(f[p15['pop']!=3],a13['f']);masks=np.zeros((len(f),2),'i4');idx=np.arange(len(f));
 def add(source,side,ix):
  ix=np.asarray(ix);side=np.asarray(side);ok=side>=0;np.bitwise_or.at(masks,(ix[ok],side[ok]),1<<source)
 for k in range(2):add(k,p[:,k],idx)
 for s in range(2):
  take=(live['mask'][:,s]&4)!=0;add(2,np.full(take.sum(),s),np.searchsorted(f,live['f'][take]))
 ix=idx[p15['pop']!=3];take=a13['pop']==2
 for k in range(2):add(3+k,o3[take,[0,17][k]],ix[take]);add(5+k,np.where(p[:,k]<0,p[:,2+k],-1),idx);s=o[:,[11,14][k]];add(7+k,np.where(s!=p[:,k],s,-1),idx)
 take=masks.any(1);ff=f[take].astype('i4');assert np.all(np.diff(ff)>0);a=dict(f=ff,dt=q['t'][ff-1]+shift,t=q['t'][ff]+shift,mask=masks[take],p=p[take,:2].astype('i1'));ff.tofile('v16_stream_f.bin');subprocess.run(['./v16_scan_original','quotes.bin','v16_stream_f.bin','v16_stream.x','v16_stream.y',str(len(q))],check=True,stdout=subprocess.DEVNULL);a['x']=np.fromfile('v16_stream.x','f4').reshape(-1,140);a['y']=np.fromfile('v16_stream.y','i4').reshape(-1,5);Z=v.static(m,a['x'],a['mask'],a['p']);O=v.batch(m,a,Z);assert np.isin(O,[-1,0,1]).all();B=[v.branch(m,a,Z,k) for k in range(2)];
 for k in range(2):np.testing.assert_array_equal(B[k][:,-1],O[:,16*k+9]);valid=a['p'][:,k]>=0;assert np.all(a['mask'][np.flatnonzero(valid),a['p'][valid,k]]&(1<<k))
 cnt=np.array([((a['mask']&(1<<k))!=0).sum(0) for k in range(9)]);counts+=cnt;rec.append(dict(month=m,distinct=len(ff),counts=cnt.tolist(),static_coordinates=Z.size,policy_coordinates=O.size,branch_coordinates=sum(b.size for b in B)));print(m,len(ff),cnt.sum(1).tolist(),flush=True)
assert (counts.sum(1)[[0,1,2,4,5,6,7,8]]>0).all(),counts
# R69 has no natural admissions in these bounded quote-shape fixtures. Exercise its distinct mask with an explicitly controlled source admission, not a historical result.
fi=int(a13['f'][np.flatnonzero(a13['pop']==2)[0]]); c=dict(f=np.array([fi],'i4'),dt=q['t'][[fi-1]]+first(7)-first(1),t=q['t'][[fi]]+first(7)-first(1),mask=np.array([[8,0]],'i4'),p=np.array([[-1,-1]],'i1'));c['f'].tofile('v16_stream_f.bin');subprocess.run(['./v16_scan_original','quotes.bin','v16_stream_f.bin','v16_stream.x','v16_stream.y',str(len(q))],check=True);c['x']=np.fromfile('v16_stream.x','f4').reshape(-1,140);c['y']=np.fromfile('v16_stream.y','i4').reshape(-1,5);Z=v.static(7,c['x'],c['mask'],c['p']);O=v.batch(7,c,Z);assert np.isfinite(Z).all();assert np.isin(O,[-1,0,1]).all();controlled=dict(source=3,month=7,fill=fi,mask=c['mask'].tolist(),status='PASS_CONTROLLED_INPUT_ONLY')
Path('v16_source_stream_fixture_receipt.json').write_text(json.dumps(dict(status='PASS',source_side_counts=counts.tolist(),controlled_R69=controlled,months=rec,scope='Original predecessor calendar-shifted fixture outputs; all nine source stream construction rules, original frozen V16 routing and branch calculations. Not full native later-month replay.',fit_called=False),indent=2)+'\n');print('PASS',counts.tolist())
