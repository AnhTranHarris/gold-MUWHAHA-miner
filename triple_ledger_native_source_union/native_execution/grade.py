import numpy as np,json
a=np.fromfile('sep8k.pred','<i8').reshape(-1,6);b=np.fromfile('sep90k.pred','<i8').reshape(-1,6)
np.testing.assert_array_equal(a,b[b[:,0]<8000])
o=np.fromfile('sep90k.orders','<i8').reshape(-1,17);p=np.fromfile('sep90k.actual_profit','<i8').reshape(-1,23);l=np.fromfile('sep90k.loss','<i8').reshape(-1,23)
assert np.all(o[o[:,0]==1,16]==1);assert o[:,13].max()==1;assert np.array_equal(p[:,:13],l[:,:13])
r=np.fromfile('sep90k.clock','<i8').reshape(-1,4)
np.testing.assert_array_equal(b[:,[0,1,3,4]],r)
rec=json.load(open('sep90k.json'));rec.update(prefix_predictions_exact=len(a),batch_invariance_exact=True,ledger_identities_exact=len(p),max_single_position=True,fixed_001_lot=True,shadow_teacher_used=False,full_runtime_approved=False,broad_clock_exact=len(r))
json.dump(rec,open('grade.json','w'),indent=2);print(json.dumps(rec,indent=2))
