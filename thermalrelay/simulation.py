"""Causal FCFS workload replay; all policies share arrivals, ambient and sensor noise."""
from dataclasses import dataclass
import hashlib,json,random
from .physics import DT,FREQUENCIES,LIMIT,advance,power,integer,number
from .model import predict,validate

FAMILIES=('steady','soft_bursts','clustered','hot_room','poor_cooling','overload')
POLICIES=('fixed','thermostat','learned')

@dataclass(frozen=True)
class Job:
    arrival:float
    cycles:float  # billions of cycles (Gcycles)
    deadline:float

@dataclass(frozen=True)
class Trace:
    seed:int
    family:str
    jobs:tuple
    ambient:tuple
    noise:tuple
    resistance:float
    capacitance:float
    @property
    def digest(self):
        # libm implementations can differ in the final bits of Gaussian samples.
        # Hash at a declared 12-decimal precision, far below modeled sensor noise.
        payload=dict(jobs=[{k:round(v,12) for k,v in j.__dict__.items()} for j in self.jobs],ambient=[round(v,12) for v in self.ambient],noise=[round(v,12) for v in self.noise],resistance=round(self.resistance,12),capacitance=round(self.capacitance,12))
        return hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()

def make_trace(seed=3001,family='clustered'):
    integer(seed,0,100000,'seed')
    if family not in FAMILIES:raise ValueError('unknown workload family')
    rng=random.Random(seed);jobs=[]
    for second in range(96):
        probability=.85
        if family in ('soft_bursts','clustered'):probability=.98 if second%16<10 else .25
        if rng.random()<probability:
            cycles=rng.uniform(1.2,3.8)
            if family=='clustered':cycles*=1.6 if second%16<10 else .6
            if family=='overload':cycles=rng.uniform(4,6)
            jobs.append(Job(float(second),cycles,second+rng.uniform(3,8)))
    ambient=42. if family=='hot_room' else 29.
    r,c=(2.,14.) if family=='poor_cooling' else (1.3,10.)
    return Trace(seed,family,tuple(jobs),tuple(ambient for _ in range(480)),tuple(rng.gauss(0,.1) for _ in range(480)),r,c)

class Controller:
    def __init__(self,policy,model,margin=2.,headroom=1.2):
        if policy not in POLICIES:raise ValueError('unknown policy')
        if policy=='learned':validate(model)
        number(margin,0,8,'margin');number(headroom,1,2,'headroom')
        self.policy,self.model,self.margin,self.headroom=policy,model,margin,headroom
        self.throttled=False
    def choose(self,now,observed,ambient,queue):
        if not queue or observed>=85:return 0.
        if self.policy=='fixed':return 3.
        if self.policy=='thermostat':
            if observed>=LIMIT:self.throttled=True
            elif observed<=LIMIT-6:self.throttled=False
            return 1. if self.throttled else 3.
        cumulative=0.;required=0.
        for remaining,deadline in queue:
            cumulative+=remaining
            required=max(required,cumulative/max(DT,deadline-now))
        target=min(3.,required*self.headroom)
        backlog=sum(q[0] for q in queue);feasible=[]
        for f in FREQUENCIES:
            utilization=min(1.,backlog/(f*DT));average=power(f)*utilization+power(0)*(1-utilization)
            if predict(self.model,observed,ambient,average)<=LIMIT-self.margin:feasible.append(f)
        if not feasible:return 0.
        return next((f for f in feasible if f>=target),feasible[-1])

def simulate(trace,policy,model,margin=2.,headroom=1.2,capture=False):
    controller=Controller(policy,model,margin,headroom);temp=trace.ambient[0];queue=[];next_job=0;completed={};history=[]
    energy=0.;hot=0.;peak=temp;served=0.;frequency_changes=0;last_frequency=0.
    for step,ambient in enumerate(trace.ambient):
        now=step*DT
        while next_job<len(trace.jobs) and trace.jobs[next_job].arrival<=now:
            queue.append([next_job,trace.jobs[next_job].cycles]);next_job+=1
        observed=temp+trace.noise[step]
        f=controller.choose(now,observed,ambient,[(remaining,trace.jobs[i].deadline) for i,remaining in queue])
        frequency_changes+=int(f!=last_frequency);last_frequency=f
        remaining_time=DT;busy=0.
        while queue and f>0 and remaining_time>1e-12:
            i,cycles=queue[0];used=min(remaining_time,cycles/f);work=used*f
            queue[0][1]-=work;served+=work;remaining_time-=used;busy+=used
            if queue[0][1]<=1e-10:
                completed[i]=now+busy;queue.pop(0)
        busy_end=advance(temp,ambient,power(f) if f else power(0),busy,trace.resistance,trace.capacitance)
        end=advance(busy_end,ambient,power(0),DT-busy,trace.resistance,trace.capacitance)
        step_peak=max(temp,busy_end,end);peak=max(peak,step_peak);hot+=DT*int(step_peak>LIMIT)
        joules=power(f)*busy+power(0)*(DT-busy);energy+=joules;temp=end
        if capture:
            late=sum(t>trace.jobs[i].deadline+1e-9 for i,t in completed.items())+sum(trace.jobs[i].deadline<now+DT for i,_ in queue)
            history.append(dict(time_s=now+DT,temperature_c=temp,observed_c=observed,ambient_c=ambient,frequency_ghz=f,power_w=joules/DT,backlog_gcycles=sum(x[1] for x in queue),energy_j=energy,late_jobs=late,completed=len(completed)))
    missed=sum(completed.get(i,float('inf'))>j.deadline+1e-9 for i,j in enumerate(trace.jobs))
    unfinished=len(trace.jobs)-len(completed)
    return dict(policy=policy,jobs=len(trace.jobs),completed=len(completed),unfinished=unfinished,missed=missed,miss_fraction=missed/max(1,len(trace.jobs)),energy_j=energy,hot_sample_s=hot,peak_c=peak,served_gcycles=served,remaining_gcycles=sum(x[1] for x in queue),total_gcycles=sum(j.cycles for j in trace.jobs),frequency_changes=frequency_changes,history=history)

def compare(model,seed=3001,family='clustered',margin=2.,headroom=1.2):
    trace=make_trace(seed,family)
    return dict(seed=seed,family=family,synthetic=True,dt_s=DT,limit_c=LIMIT,margin=margin,headroom=headroom,trace_hash=trace.digest,jobs=[j.__dict__ for j in trace.jobs],results={p:simulate(trace,p,model,margin,headroom,True) for p in POLICIES})
