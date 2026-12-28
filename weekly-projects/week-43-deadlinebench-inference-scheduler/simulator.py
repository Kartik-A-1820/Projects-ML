"""Offline token-tick scheduler. Online policies never receive latent output lengths."""
import argparse
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, replace
import json
import random
import resource
import time


@dataclass(frozen=True)
class Offer:
    id: int
    arrival: int
    prompt: int
    estimate: int
    max_output: int
    deadline: int
    tenant: int


@dataclass(frozen=True)
class Request:
    offer: Offer
    actual_output: int
    cancel: int = 0  # future event, visible to scheduler only when due


@dataclass
class Progress:
    offer: Offer
    prefilled: int = 0
    decoded: int = 0
    admitted_at: int = 0
    last_service: int = 0
    token_times: list = None

    def __post_init__(self):
        if self.token_times is None:
            self.token_times = []


def reservation(offer):
    return offer.prompt + offer.max_output


def priority(offer, now, policy, p=0, d=0, last_service=None, aging=24):
    """Pure public policy: no Request or future completion data."""
    age = now - (offer.arrival if last_service is None else last_service)
    remaining = max(0, offer.prompt - p) + max(1, offer.estimate - d)
    if policy == 'fcfs':
        rank = offer.arrival
    elif policy == 'edf':
        rank = offer.deadline
    elif policy == 'slack':
        rank = offer.deadline - now - remaining
    else:
        raise ValueError(policy)
    return (0, -age, offer.id) if age >= aging else (1, rank, offer.id)


def workload(n, seed=42):
    """Fixed latent trace, configurable public prediction error applied separately."""
    r = random.Random(seed)
    out = []
    for i in range(n):
        arrival = i // 8 * 3
        prompt, actual = r.randint(8, 64), r.randint(4, 24)
        deadline = arrival + r.randint(40, 180)
        tenant = i % 4
        # Public max is a configured generation limit, not actual output.
        offer = Offer(i, arrival, prompt, 14, 24, deadline, tenant)
        out.append(Request(offer, actual, 0))
    return out


def with_prediction_error(trace, factor, seed=4242):
    """Synthetic predictor. Noise is generated once per offer, then reused across policies.
    This experimental generator can observe actual lengths; the online simulator policy cannot."""
    r = random.Random(seed)
    return [replace(req, offer=replace(req.offer, estimate=max(1, min(
        req.offer.max_output, round(req.actual_output * (1 + factor * r.uniform(-1, 1)))
    )))) for req in trace]


def pct(xs):
    xs = sorted(xs)
    return {str(q): xs[(len(xs)-1)*q//100] if xs else None for q in (50,95,99)}


def simulate(trace, policy='fcfs', capacity=1024, budget=64, chunk=16,
             queue_limit=128, aging=24, audit=False, max_tick=1000000):
    if min(capacity, budget, chunk, queue_limit, aging, max_tick) <= 0:
        raise ValueError('positive limits required')
    if policy not in ('fcfs','edf','slack'):
        raise ValueError(policy)
    trace = sorted(trace, key=lambda r:(r.offer.arrival,r.offer.id))
    offers = {r.offer.id:r.offer for r in trace}
    if len(offers) != len(trace):
        raise ValueError('duplicate request id')
    # Environment validates trace independently. Private completion oracle is not policy.
    hidden = {r.offer.id:r.actual_output for r in trace}
    cancel_at = {r.offer.id:r.cancel for r in trace if r.cancel}
    for r in trace:
        o = r.offer
        if not (o.arrival >= 0 and o.prompt >= 1 and
                1 <= o.estimate <= o.max_output and
                1 <= r.actual_output <= o.max_output and
                o.deadline >= o.arrival and
                (not r.cancel or r.cancel >= o.arrival)):
            raise ValueError('invalid trace range')
    waiting = []
    active = {}
    results = {}
    admitted = set()
    events = []
    used = peak = i = t = 0
    max_wait_service = 0

    def log(*entry):
        if audit:
            events.append((t,*entry))

    def finish(o,status,p=None):
        assert o.id not in results
        times = tuple(p.token_times) if p else ()
        results[o.id] = dict(status=status,end=t if status!='completed' else t+1,
                             token_times=times, tenant=o.tenant,
                             admitted=o.id in admitted)
        log('terminal',o.id,status)

    while i<len(trace) or waiting or active:
        if not waiting and not active and i<len(trace):
            t = max(t,trace[i].offer.arrival)
        if t>max_tick:
            raise RuntimeError('tick limit')
        while i<len(trace) and trace[i].offer.arrival<=t:
            o=trace[i].offer
            i+=1
            if cancel_at.get(o.id, t+1)<=t:
                finish(o,'cancelled')
            elif reservation(o)>capacity or len(waiting)>=queue_limit:
                finish(o,'rejected')
            else:
                waiting.append(o)
                log('queued',o.id)
        for o in waiting[:]:
            if cancel_at.get(o.id,t+1)<=t:
                waiting.remove(o)
                finish(o,'cancelled')
        for rid,p in list(active.items()):
            if cancel_at.get(rid,t+1)<=t:
                used-=reservation(p.offer)
                del active[rid]
                finish(p.offer,'cancelled',p)
        # Aging: when an aged oldest eligible request cannot fit, stop new
        # reservations for this tick. Existing active requests drain capacity.
        for o in sorted(waiting,key=lambda o:priority(o,t,policy,aging=aging)):
            if used+reservation(o)<=capacity:
                waiting.remove(o)
                used+=reservation(o)
                admitted.add(o.id)
                active[o.id]=Progress(o,admitted_at=t,last_service=t)
                log('admit',o.id,reservation(o))
            elif t-o.arrival>=aging:
                log('aged_block',o.id)
                break
        peak=max(peak,used)
        assert 0<=used<=capacity
        left=budget
        # Age measured from observed last service; all ranking inputs public.
        ordered=sorted(active.values(),key=lambda p:priority(
            p.offer,t,policy,p.prefilled,p.decoded,p.last_service,aging))
        for p in ordered:
            if not left:
                break
            o=p.offer
            assert t>=o.arrival
            max_wait_service=max(max_wait_service,t-p.last_service)
            p.last_service=t
            if p.prefilled<o.prompt:
                step=min(chunk,left,o.prompt-p.prefilled)
                p.prefilled+=step
                left-=step
                log('prefill',o.id,step)
            else:
                p.decoded+=1
                left-=1
                p.token_times.append(t+1)
                log('decode',o.id)
                # Completion is emitted only after consuming a decode token.
                # No policy method reads the private length.
                if p.decoded==hidden[o.id]:
                    used-=reservation(o)
                    del active[o.id]
                    finish(o,'completed',p)
        assert 0<=left<=budget and used==sum(reservation(p.offer) for p in active.values())
        assert used<=capacity
        t+=1
    assert len(results)==len(offers) and used==0
    completed=[(offers[rid],v) for rid,v in results.items() if v['status']=='completed']
    good=sum(v['end']<=o.deadline for o,v in completed)
    gaps=[b-a for _,v in completed for a,b in zip(v['token_times'],v['token_times'][1:])]
    tenants={}
    for rid,o in offers.items():
        k=str(o.tenant)
        if k not in tenants:
            tenants[k]={name:0 for name in ('offered','admitted','completed','rejected','cancelled','slo_pass')}
        v=results[rid]
        c=tenants[k]
        c['offered']+=1
        c['admitted']+=v['admitted']
        c[v['status']]+=1
        c['slo_pass']+=v['status']=='completed' and v['end']<=o.deadline
    for c in tenants.values():
        c['goodput']=c['slo_pass']/c['offered']
    return dict(offered=len(trace),admitted=len(admitted),
        statuses=dict(Counter(v['status'] for v in results.values())),
        slo_pass=good,goodput=good/max(1,len(trace)),
        ttft=pct([v['token_times'][0]-o.arrival for o,v in completed]),
        latency=pct([v['end']-o.arrival for o,v in completed]),
        itl=pct(gaps),itl_samples=len(gaps),
        itl_requests=sum(len(v['token_times'])>1 for _,v in completed),
        peak_kv=peak,max_observed_service_gap=max_wait_service,tenants=tenants,
        results=results,events=events)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--n',type=int,default=10000)
    p.add_argument('--config',default='config.json')
    p.add_argument('--sample', help='JSON array of Request objects with nested offer')
    a=p.parse_args()
    with open(a.config) as f:
        cfg=json.load(f)
    seed=cfg.pop('seed')
    errors=cfg.pop('prediction_error_factors')
    if a.sample:
        with open(a.sample) as f:
            base=[Request(Offer(**r['offer']),r['actual_output'],r.get('cancel',0)) for r in json.load(f)]
        scenarios=[('provided',base)]
    else:
        base=workload(a.n,seed)
        scenarios=[(str(e),with_prediction_error(base,e,seed+99)) for e in errors]
    out={'units':'synthetic integer ticks, not measured inference latency','scenarios':{}}
    for label,trace in scenarios:
        prediction_mae=sum(abs(r.offer.estimate-r.actual_output) for r in trace)/max(1,len(trace))
        entry={'prediction_mae_tokens':prediction_mae,'results':{}}
        for policy in ('fcfs','edf','slack'):
            start=time.perf_counter()
            result=simulate(trace,policy,**cfg)
            result.pop('results')
            result.pop('events')
            result['wall_seconds']=time.perf_counter()-start
            result['peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            entry['results'][policy]=result
        out['scenarios'][label]=entry
    print(json.dumps(out,indent=2))
if __name__=='__main__':
    main()
