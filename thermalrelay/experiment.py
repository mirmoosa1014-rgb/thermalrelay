"""Reproduce calibration, validation-only controller selection, and held-out evaluation."""
import argparse,csv,json
from pathlib import Path
from statistics import mean
from .model import fit,evaluate
from .simulation import make_trace,simulate,compare,POLICIES

def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')

def objective(row):
    return row['miss_fraction']+row['hot_sample_s']/120+row['energy_j']/20000

def run(output=Path('results'),quick=False):
    train=list(range(1001,1009));validation=list(range(2101,2103 if quick else 2109));test=list(range(3001,3003 if quick else 3025))
    model=fit(train);tuning=[]
    for margin in (0.,2.,4.):
        for headroom in (1.,1.2,1.5):
            scores=[objective(simulate(make_trace(seed,family),'learned',model,margin,headroom)) for seed in validation for family in ('steady','soft_bursts')]
            tuning.append(dict(margin=margin,headroom=headroom,score=mean(scores)))
    best=min(tuning,key=lambda r:r['score']);rows=[]
    for family in ('clustered','hot_room','poor_cooling','overload'):
        for seed in test:
            trace=make_trace(seed,family)
            for policy in POLICIES:
                row=simulate(trace,policy,model,best['margin'],best['headroom']);row.pop('history')
                rows.append(dict(family=family,seed=seed,trace_hash=trace.digest,**row))
    summary={family:{policy:{key:mean(r[key] for r in rows if r['family']==family and r['policy']==policy) for key in ('energy_j','miss_fraction','hot_sample_s','peak_c')} for policy in POLICIES} for family in ('clustered','hot_room','poor_cooling','overload')}
    pairs=[]
    for r in rows:
        if r['policy']=='learned':
            baseline=next(b for b in rows if b['seed']==r['seed'] and b['family']==r['family'] and b['policy']=='thermostat')
            pairs.append((r['miss_fraction']-baseline['miss_fraction'],r['family'],r['seed']))
    delta,family,seed=max(pairs)
    report=dict(synthetic=True,train_seeds=train,validation_seeds=validation,test_seeds=test,selection_objective='miss_fraction + hot_sample_s / 120 + energy_j / 20000',tuning=tuning,selected=best,model_evaluation={name:evaluate(model,list(range(2001,2009)),resistance,capacitance) for name,resistance,capacitance in [('nominal',1.3,10.),('poor_cooling',2.,14.)]},summary=summary,rows=rows,counterexample=dict(family=family,seed=seed,miss_fraction_delta=delta,selection='Largest learned-minus-thermostat miss fraction on test set; post-hoc illustration only.'))
    save(output/'benchmark.json',report);save(output/'thermal.json',model)
    save(output/'demo.json',compare(model,seed,family,best['margin'],best['headroom']))
    with (output/'metrics.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(selected=best,summary=summary,counterexample=report['counterexample']),indent=2))
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--quick',action='store_true');parser.add_argument('--output',type=Path);args=parser.parse_args()
    run(args.output or Path('results/quick' if args.quick else 'results'),args.quick)
