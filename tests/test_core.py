import math,unittest
from thermalrelay.physics import advance,power,DT
from thermalrelay.model import fit,samples,evaluate,validate,predict
from thermalrelay.simulation import make_trace,simulate,Controller,Trace,Job,POLICIES

class PhysicsTests(unittest.TestCase):
    def test_zero_time_and_equilibrium(self):
        self.assertEqual(advance(40,25,10,0),40)
        self.assertAlmostEqual(advance(38,25,10,10),38)
    def test_cooling_and_semigroup(self):
        self.assertLess(advance(60,25,0,1),60)
        self.assertAlmostEqual(advance(advance(40,25,15,3),25,15,7),advance(40,25,15,10))
    def test_initial_derivative(self):
        self.assertAlmostEqual((advance(40,25,20,1e-5)-40)/1e-5,(20-(40-25)/1.3)/10,places=5)
    def test_invalid_numbers(self):
        for x in (float('nan'),float('inf'),True,-1):
            with self.assertRaises(ValueError):power(x)
    def test_power_monotonic(self):
        self.assertLess(power(0),power(1));self.assertLess(power(2),power(3))

class ModelTests(unittest.TestCase):
    def test_fit_and_holdout(self):
        m=fit(range(1001,1009));self.assertLess(evaluate(m,range(2001,2009))['rmse_c'],.2)
        self.assertAlmostEqual(m['alpha'],1-math.exp(-DT/13),delta=.002)
        self.assertAlmostEqual(m['beta'],1.3*(1-math.exp(-DT/13)),delta=.002)
    def test_schema_rejection(self):
        m=fit([1001]);m['features']=['wrong']
        with self.assertRaises(ValueError):validate(m)
        m=fit([1001]);m['beta']=float('nan')
        with self.assertRaises(ValueError):validate(m)
    def test_seed_iterator_preserves_training_provenance(self):
        seeds=[1001,1002,1003]
        expected=fit(seeds)
        actual=fit(iter(seeds))
        self.assertEqual(actual,expected)
        self.assertEqual(actual['train_seeds'],seeds)
        self.assertEqual(actual['rows'],480*len(seeds))

    def test_deterministic_training(self):self.assertEqual(fit([1,2]),fit([1,2]))

class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.model=fit(range(1001,1009))
    def test_deterministic_trace(self):self.assertEqual(make_trace().digest,make_trace().digest)
    def test_work_conservation_and_bounds(self):
        trace=make_trace(3001,'overload')
        for p in POLICIES:
            r=simulate(trace,p,self.model,capture=True)
            self.assertAlmostEqual(r['served_gcycles']+r['remaining_gcycles'],r['total_gcycles'])
            self.assertEqual(r['completed']+r['unfinished'],r['jobs'])
            self.assertGreaterEqual(r['missed'],r['unfinished'])
            self.assertTrue(all(0<=h['frequency_ghz']<=3 and h['backlog_gcycles']>=0 for h in r['history']))
            self.assertAlmostEqual(sum(h['power_w']*DT for h in r['history']),r['energy_j'])
    def test_partial_tick_completion_and_idle_energy(self):
        t=Trace(0,'test',(Job(0,.3,1),),(25.,),(0.,),1.3,10.)
        r=simulate(t,'fixed',self.model)
        self.assertEqual(r['completed'],1);self.assertEqual(r['missed'],0)
        self.assertAlmostEqual(r['energy_j'],power(3)*.1+power(0)*.15)
    def test_no_future_arrivals(self):
        t=Trace(0,'test',(Job(1,1,3),),tuple(25. for _ in range(8)),(0.,)*8,1.3,10.)
        h=simulate(t,'learned',self.model,capture=True)['history']
        self.assertTrue(all(x['frequency_ghz']==0 for x in h[:4]))
    def test_hard_guard_and_empty_queue(self):
        for p in POLICIES:
            c=Controller(p,self.model);self.assertEqual(c.choose(0,85,25,[(10,2)]),0)
            self.assertEqual(c.choose(0,25,25,[]),0)
    def test_policy_inputs(self):
        with self.assertRaises(ValueError):make_trace(True)
        with self.assertRaises(ValueError):make_trace(family='x')
        with self.assertRaises(ValueError):Controller('learned',self.model,margin=float('nan'))
    def test_thermostat_hysteresis(self):
        c=Controller('thermostat',self.model);q=[(10,2)]
        self.assertEqual([c.choose(0,t,25,q) for t in (69,70,67,64)],[3,1,1,3])
