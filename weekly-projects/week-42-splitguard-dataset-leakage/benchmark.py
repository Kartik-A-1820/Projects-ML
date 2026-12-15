import random,time,tracemalloc,json
from splitguard import pairs
r=random.Random(42); h=[r.getrandbits(64) for _ in range(9900)]; h += [h[i]^15 for i in range(100)]
tracemalloc.start(); t=time.perf_counter(); e,n=pairs(h,4); elapsed=time.perf_counter()-t; peak=tracemalloc.get_traced_memory()[1]; known={(i,9900+i) for i in range(100)}; found=set(e)
print(json.dumps(dict(hashes=len(h),seconds=elapsed,peak_traced_bytes=peak,candidates=n,edges=len(e),precision=len(found&known)/max(1,len(found)),recall=len(found&known)/len(known)),indent=2))
