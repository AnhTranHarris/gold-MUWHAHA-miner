"""Compare exact matured events, order and timestamps under irregular quotes."""
import random,bisect,json
rng=random.Random(41001);events=0
for case in range(140):
 t=[0]
 for i in range(2000):t.append(t[-1]+rng.choice([0,0,1,5,20,200,1000,3000,90000]))
 offers=[i for i in range(1,len(t)-1) if rng.random()<.31]
 for v in (14,15,16,17):
  pending=[];old=set();new=set();order0=[];order1=[]
  for j,now in enumerate(t):
   if j-1 in offers:pending.append(j-1)
   def due(d):return now>=t[d+1]+32000 and (v!=15 or now>t[d]+35000)
   a=[d for d in pending if d not in old and due(d)]
   if j:
    seek=bisect.bisect_right(t,t[j-1]-32000,0,j)-1
    if v==15:seek=min(seek,bisect.bisect_right(t,t[j-1]-35001,0,j))
   else:seek=-1
   b=[]
   for d in pending[bisect.bisect_left(pending,seek):]:
    if now<t[d+1]+32000:break
    if d not in new and due(d):b.append(d)
   assert a==b,(case,v,j,a,b)
   old.update(a);new.update(b);order0.extend((j,d) for d in a);order1.extend((j,d) for d in b)
   def end(d):return now>(t[d+1]+64000 if v==14 else t[d]+125000)
   x=[d for d in pending if d in old and end(d)]
   y=[]
   for d in pending:
    if not end(d):break
    if d in new:y.append(d)
   assert x==y,(case,v,j,x,y)
   gone=set(x);pending=[d for d in pending if d not in gone];events+=len(a)+len(x)
  assert order0==order1
print(json.dumps(dict(cases=140,quotes_per_case=2001,ordered_maturation_and_counter_callbacks_exact=events,duplicates_and_gaps=True)))
