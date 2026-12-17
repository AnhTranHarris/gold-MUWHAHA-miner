"""Ordinary native H02 pretraining consumer; no research replay flags or fit.
Use complete source populations for frozen inference and eligible targets;
materialize native matches only, leaving unmatched reference populations
accessible through the original streaming source iterator.
"""
from h02_learning_connection import H02Targets,H02LearningRecipients,VARIANTS,LANES
from h02_reference_connection import H02Recipients,SCHEDULES
from v12_book_inputs import api,ptr,P,I,L
import numpy as np

def connect_h02_native(lib,h,book,raw,month,cutoff,witness_limit=None):
    ref=H02Targets(raw,month)
    # The native handle has received ordinals [0, cutoff). Source forecasts and
    # labels are not allowed to read further, even though full raw tape is pinned.
    count=api(lib,'hg_aovl_lane_count',[P,I,I,I,I]);lane=api(lib,'hg_aovl_lane_read',[P,I,I,I,I,I,L,P,P,P,P]);m=np.empty(14,'i8');hh=np.empty(300,'f8');p=np.empty(24,'f8');r1=np.empty(134,'f4')
    anchors=set()
    for key in LANES:
        for i in range(count(h,*key)):
            if lane(h,*key,i,cutoff,ptr(m),ptr(hh),ptr(p),ptr(r1)):anchors.add(int(m[1]))
    # Independent original source channels. Anchor filter affects delivery, not
    # decisions or the original i%3 sampling; unmatched originals remain in the
    # source iterator and can be spooled without changing the native population.
    forecasts=[];targets=[];source_forecast=[];source_target=[]
    for variant in VARIANTS:
        for schedule in SCHEDULES:
            source_forecast.append(ref.replay(variant,schedule,cutoff,forecasts.append,anchors))
        source_target.append(ref.collect(variant,cutoff,targets.append,anchors))
    receiver=H02Recipients(ref,cutoff,forecasts);a=receiver.connect(lib,h,book,cutoff,witness_limit=witness_limit)
    learning=H02LearningRecipients(month,targets);b=learning.connect(lib,h,book,cutoff,witness_limit=witness_limit)
    # Expose actual recipient histories as well as receipts, for training after
    # explicit authorization. No mutable learner / source table is constructed.
    return receiver,learning,dict(source_forecasts=source_forecast,source_targets=source_target,reference=a,learning=b,fit_called=False,authority_changed=False)
