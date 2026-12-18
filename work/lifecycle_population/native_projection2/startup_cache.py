"""Change code compilation transport only; original adaptive owner is retained."""
from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent
def install():
    import r4_memory
    W=D.parent.parent
    for rel,digest in json.loads((D/'r4_pins.json').read_text()).items():
        if hashlib.sha256((W/rel).read_bytes()).hexdigest()!=digest:
            raise RuntimeError("Unqualified R4 source/cache: "+rel)
    from native_projection2.r4_cached import memory_last
    r4_memory.step=memory_last
    return memory_last
def receipt():
    from native_projection2.r4_cached import memory_last
    return dict(cache_hits=sum(memory_last._cache_hits.values()),
                cache_misses=sum(memory_last._cache_misses.values()),
                signatures=len(memory_last.signatures))
