"""Counterfactual ID-order and aging diagnostics; no causal fairness guarantee."""
import json
from dataclasses import replace
from simulator import simulate,workload,with_prediction_error

def summarize(v):
    return {
        'slo_pass':v['slo_pass'],'goodput':v['goodput'],
        'tenant_goodput':{k:x['goodput'] for k,x in v['tenants'].items()},
        'gap':max(x['goodput'] for x in v['tenants'].values())-min(x['goodput'] for x in v['tenants'].values()),
        'max_observed_service_gap':v['max_observed_service_gap'],
    }

trace=with_prediction_error(workload(10000),0.5,141)
# Reverse IDs within each same-arrival burst; preserve tenant/actual/prompt/deadline.
alternate=[]
for i in range(0,len(trace),8):
    batch=trace[i:i+8]
    alternate.extend(replace(r,offer=replace(r.offer,id=s.offer.id)) for r,s in zip(batch,reversed(batch)))
out={}
for p in ('fcfs','edf','slack'):
    out[p]={'standard':summarize(simulate(trace,p)),
            'reverse_same_tick_ids':summarize(simulate(alternate,p)),
            'aging_disabled_for_trace':summarize(simulate(trace,p,aging=1000000))}
print(json.dumps(out,indent=2))
