import json,hashlib
from plerci_opportunity_teacher_connection import *
q=qload(2)[:35116];z=dict(np.load(W/'plerci_chain_native_actual_fixture.npz'));assert hashlib.sha256(memoryview(q)).hexdigest()==str(z['quote_hash']);assert int(z['out'][:,5].sum())==round(z['st'][0]-50000)
front,ref=journal_frontier(q,z['f'],z['s'],z['out'],2,json.loads((W/'h06r4klm_native_witness/native_routes.json').read_text())['lanes']);seq=SequenceReceiver(front,z['f'][::2],ref);initial=InitialReceiver(seq)
# Only new stress consumer: original scanner and existing native label logic.
cache={}
for l in front.lane_map:
    key=ast.literal_eval(l['key']);ps=[]
    for i in l['paths']:
        if i not in cache:
            p=seq.packet(i);r=p['record'];a=dict(j=p['j'],typ=p['typ'],X=p['base']);a['y'],a['known']=native_labels(q,p,a['j'],a['typ'],False);cache[i]=dict(record=r,shock=a)
        ps.append(cache[i])
    initial.lanes[key]=ps
import ctypes as C
ids=np.flatnonzero(z['out'][:,0]==1);o=z['out'][ids];units=o[:,16];assert (units>0).all();anchors=np.ascontiguousarray(np.column_stack([z['f'][ids],np.where(o[:,14],o[:,1],-1),z['s'][ids],units,np.where(o[:,14],o[:,5]//units,0)]),'i8');d=np.empty((len(ids),23),'i8');l=np.empty_like(d)
lib=C.CDLL(str(W/'plerci_native_book_reference.so'));fn=lib.ledger_reference;fn.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p];fn.restype=C.c_int;assert fn(ptr(q),len(q),ptr(anchors),len(anchors),ptr(d),ptr(l))==len(ids)
records=native_book_records(q,z['f'],z['s'],z['out'],d,l)
expected={tuple(r['identity']):(r['exit'],r['cash']) for r in front.records if r['exit']>=0};observed={tuple(r['identity']):(r['exit'],r['cash']) for r in records};assert expected==observed,(len(expected),len(observed))
pop=MatureOpportunity(q,z['f'],z['s'],z['out'],records,complete_journal=True);cut=int(q['t'][-1])+1;rec=pop.attach(initial,cut);assert rec['recipient_origins']==54 and rec['deferred_bindings']>0
for k in initial.opportunity_value:
    ident,j=k;b,d=ident[1:];a=pop.query(b,d,j,cut);assert a is not None and a[:2]==initial.opportunity_value[k];assert pop.query(b,d,j,a[1]) is None
print('NATIVE',json.dumps(rec),flush=True)
source=json.loads((W/'plerci_opportunity_teacher_receipt.json').read_text())['source']
(W/'plerci_opportunity_teacher_receipt.json').write_text(json.dumps(dict(native=rec,native_ledger_header_records=len(records),native_ledger_exact_match=True,source=source,quotes=len(q),closed=int(z['out'][:,14].sum()),quote_hash=str(z['quote_hash']),fit_called=False,authority_changed=False),indent=2)+'\n')
aff=AffordableTeacher(pop,initial.lanes,2);ar=aff.connect(cut);assert ar['recipient_origins']==54 and ar['bindings']>0
# independent direct scalar verification of selected child and censoring for
# valid native rows, with signed cash (not objective) for all affordability.
from plerci_capital_connection import UTILITY
for key,(bs,_) in aff.cache.items():
    if key[1]!='own' or key[0][2]!=-1:continue
    z=aff.opportunity(key,cut);ids,f,t,X,cost,known,m,close,net=aff.stream(bs,cut)
    for i in np.flatnonzero(z['known']):
        eligible=np.flatnonzero((t>close[i])&(t<=close[i]+120000));out=[]
        for k in K:
            cap=cost[i]+k;aa=eligible[cost[eligible]<=cap+net[i]];bb=eligible[cost[eligible]<=cap];a=int(aa[0]) if len(aa) else -1;b=int(bb[0]) if len(bb) else -1;assert (a<0 or known[a]) and (b<0 or known[b]);av=net[a] if a>=0 else 0.;bv=net[b] if b>=0 else 0.;out.append([UTILITY(k+net[i]+av)-UTILITY(k+bv),int(b>=0 and a<0),int(a>=0 and b<0),net[i]+av-bv])
        np.testing.assert_allclose(z['signed_labels'][i],out,rtol=1e-6,atol=1e-6)
print('AFFORDABLE',json.dumps(ar),flush=True)
p=W/'plerci_opportunity_teacher_receipt.json';r=json.loads(p.read_text());r['native_first_affordable']=ar;p.write_text(json.dumps(r,indent=2)+'\n')
