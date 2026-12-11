"""Locally fitted two-feature linear thermal predictor, stored as readable JSON."""
import json,math,random
from pathlib import Path
from .physics import DT,advance,number
FEATURES=['ambient_c - observed_c','average_power_w']

def samples(seed,resistance=1.3,capacitance=10.):
    rng=random.Random(seed);ambient=rng.uniform(24,34);temp=ambient;observed=temp+rng.gauss(0,.1);rows=[]
    for step in range(480):
        if step%12==0:watts=rng.uniform(2,43)
        nxt=advance(temp,ambient,watts,DT,resistance,capacitance);measured=nxt+rng.gauss(0,.1)
        rows.append((ambient-observed,watts,measured-observed))
        temp,observed=nxt,measured
    return rows

def fit(seeds):
    seeds=list(seeds)
    rows=[r for seed in seeds for r in samples(seed)]
    xx=sum(x*x for x,p,y in rows);xp=sum(x*p for x,p,y in rows);pp=sum(p*p for x,p,y in rows)
    xy=sum(x*y for x,p,y in rows);py=sum(p*y for x,p,y in rows);det=xx*pp-xp*xp
    if det<=1e-12:raise ValueError('calibration lacks excitation')
    model=dict(schema=1,dt_s=DT,features=FEATURES,alpha=(xy*pp-py*xp)/det,beta=(py*xx-xy*xp)/det,train_seeds=list(seeds),rows=len(rows))
    validate(model);return model

def validate(model):
    if not isinstance(model,dict) or model.get('schema')!=1 or model.get('features')!=FEATURES or model.get('dt_s')!=DT:raise ValueError('incompatible model schema')
    number(model.get('alpha'),.00001,.5,'alpha');number(model.get('beta'),.00001,1.,'beta')
    return model

def predict(model,temp,ambient,watts):
    return temp+model['alpha']*(ambient-temp)+model['beta']*watts

def evaluate(model,seeds,resistance=1.3,capacitance=10.):
    errors=[model['alpha']*x+model['beta']*p-y for seed in seeds for x,p,y in samples(seed,resistance,capacitance)]
    return dict(rmse_c=math.sqrt(sum(e*e for e in errors)/len(errors)),mae_c=sum(abs(e) for e in errors)/len(errors),samples=len(errors))

def load(path):
    return validate(json.loads(Path(path).read_text()))
