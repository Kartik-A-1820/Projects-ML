import unittest
from dataclasses import replace
from simulator import Offer,Request,simulate,workload,with_prediction_error,reservation

def req(i,arrival,prompt,out,deadline,tenant=0,cancel=0,estimate=None,cap=None):
    return Request(Offer(i,arrival,prompt,estimate or out,cap or out,deadline,tenant),out,cancel)

class Tests(unittest.TestCase):
    def test_oracle(self):
        # arrive t5, prefill at t5,6 then decode t7,8 => tokens 8,9
        o=simulate([req(0,5,2,2,20)],budget=1)
        self.assertEqual(o['results'][0]['token_times'],(8,9))
        self.assertEqual(o['results'][0]['end'],9)
        self.assertEqual(o['itl'],{'50':1,'95':1,'99':1})
        self.assertEqual(o['itl_samples'],1)
    def test_cancel(self):
        a=req(0,0,4,4,20,cancel=1)
        b=req(1,1,4,4,30,tenant=1)
        v=simulate([a,b],capacity=8,budget=1)
        self.assertEqual(v['statuses'],{'cancelled':1,'completed':1})
        self.assertEqual(v['admitted'],2)
    def test_reject_public_bound(self):
        for policy in ('fcfs','edf','slack'):
            a=req(0,0,8,2,40,estimate=4,cap=9)
            b=replace(a,actual_output=9)
            for job in (a,b):
                self.assertEqual(simulate([job],policy,capacity=12)['statuses'],{'rejected':1})
            self.assertEqual(simulate([a],policy,capacity=17)['statuses'],{'completed':1})
            self.assertEqual(simulate([b],policy,capacity=17)['statuses'],{'completed':1})
    def test_hidden_completion_prefix(self):
        a=req(1,0,8,2,30,estimate=4,cap=9)
        b=req(2,0,8,6,30,tenant=1,estimate=4,cap=9)
        for policy in ('fcfs','edf','slack'):
            x=simulate([a,b],policy,capacity=100,budget=1,chunk=1,audit=True)
            y=simulate([replace(a,actual_output=9),b],policy,capacity=100,budget=1,chunk=1,audit=True)
            def prefix(events):
                out=[]
                for event in events:
                    if event[1:] == ('terminal',1,'completed'):
                        break
                    out.append(event)
                return out
            # Compare through the earlier run's first actual divergent observation,
            # including the decode step immediately preceding it.
            px=prefix(x['events'])
            self.assertEqual(px,y['events'][:len(px)])
    def test_repeat(self):
        t=with_prediction_error(workload(200),0.5)
        self.assertEqual(simulate(t),simulate(t))
    def test_accounting_and_tenants(self):
        t=with_prediction_error(workload(200),1.0)
        for p in ('fcfs','edf','slack'):
            v=simulate(t,p,capacity=128,budget=8)
            self.assertEqual(sum(v['statuses'].values()),len(t))
            self.assertEqual(sum(c['offered'] for c in v['tenants'].values()),len(t))
            self.assertEqual(sum(c['slo_pass'] for c in v['tenants'].values()),v['slo_pass'])
            self.assertEqual(sum(c['admitted'] for c in v['tenants'].values()),v['admitted'])
            self.assertEqual(v['goodput'],v['slo_pass']/len(t))
            self.assertLessEqual(v['peak_kv'],128)
    def test_age_priority_and_no_stranded_job(self):
        # large job must wait until both small reservations drain; aging blocks later admissions
        t=[req(0,0,1,5,200,cap=5),req(1,1,4,4,200),
           req(2,2,1,2,15),req(3,3,1,2,15)]
        v=simulate(t,'edf',capacity=8,budget=1,chunk=1,aging=2,audit=True)
        self.assertEqual(v['statuses'],{'completed':4})
        self.assertTrue(any(e[1]=='aged_block' and e[2]==1 for e in v['events']))
    def test_prediction_change_keeps_actual_trace(self):
        t=workload(100)
        a=with_prediction_error(t,0)
        b=with_prediction_error(t,1)
        self.assertEqual([r.actual_output for r in a],[r.actual_output for r in b])
        self.assertEqual([reservation(r.offer) for r in a],[reservation(r.offer) for r in b])
        self.assertTrue(any(x.offer.estimate!=y.offer.estimate for x,y in zip(a,b)))
    def test_tenant_relabel_and_insertion_order(self):
        t=with_prediction_error(workload(100),0.5)
        # Tenant id is reporting only; ID tie-break intentionally stable.
        alt=[replace(r,offer=replace(r.offer,tenant=9-r.offer.tenant)) for r in reversed(t)]
        for p in ('fcfs','edf','slack'):
            a=simulate(t,p)['results']; b=simulate(alt,p)['results']
            self.assertEqual({i:(v['status'],v['end'],v['token_times']) for i,v in a.items()},
                             {i:(v['status'],v['end'],v['token_times']) for i,v in b.items()})
    def test_invalid_duplicate(self):
        a=req(0,0,1,1,20)
        with self.assertRaises(ValueError): simulate([a,a])
        with self.assertRaises(ValueError): simulate([replace(a,actual_output=2)])

if __name__=='__main__': unittest.main()
