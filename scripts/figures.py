"""Plot committed measurements; never manufacture chart values."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
b=json.loads((ROOT/'results/benchmark.json').read_text());demo=json.loads((ROOT/'results/demo.json').read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.facecolor':'#fff8f0','figure.facecolor':'#e7d7c3','axes.spines.top':False,'axes.spines.right':False,'svg.hashsalt':'thermalrelay'})
colors={'fixed':'#b93e2c','thermostat':'#3e6ba8','learned':'#2f6f6a'}
fig,axes=plt.subplots(2,2,figsize=(13,9),layout='constrained')
for p,c in colors.items():
    rows=[r for r in b['rows'] if r['policy']==p]
    axes[0,0].scatter([r['energy_j'] for r in rows],[100*r['miss_fraction'] for r in rows],s=12,alpha=.35,color=c,label=p)
axes[0,0].set(title='A · Energy is not the same as useful work',xlabel='Energy over 120 s (J)',ylabel='Missed deadlines (%)');axes[0,0].legend()
for offset,(p,c) in enumerate(colors.items()):
    values=[b['summary'][f][p]['hot_sample_s'] for f in b['summary']]
    axes[0,1].bar([i+(offset-1)*.24 for i in range(4)],values,.24,color=c,label=p)
axes[0,1].set(xticks=range(4),xticklabels=['Clustered','Hot room','Poor cooling','Overload'],title='B · Mean sampled thermal exposure',ylabel='Time touching >70°C (s)')
for p,c in colors.items():
    hist=demo['results'][p]['history'];axes[1,0].plot([h['time_s'] for h in hist],[h['temperature_c'] for h in hist],color=c,label=p)
axes[1,0].axhline(70,color='#7a6556',ls='--',lw=1);axes[1,0].set(title=f"C · Overload counterexample, seed {demo['seed']}",xlabel='Time (s)',ylabel='True simulated temperature (°C)')
for i,f in enumerate(b['summary']):
    deltas=[]
    for seed in b['test_seeds']:
        rows={r['policy']:r for r in b['rows'] if r['seed']==seed and r['family']==f}
        deltas.append(100*(rows['learned']['miss_fraction']-rows['thermostat']['miss_fraction']))
    axes[1,1].scatter([i+(j%5-2)*.035 for j in range(len(deltas))],deltas,color='#2f6f6a',s=18,alpha=.6)
axes[1,1].axhline(0,color='#7a6556',ls='--');axes[1,1].set(xticks=range(4),xticklabels=['Clustered','Hot room','Poor cooling','Overload'],title='D · Paired deadline cost of learned control',ylabel='Learned − thermostat (percentage points)')
fig.suptitle('THERMALRELAY · Held-out synthetic experiments\n24 seeds per family · identical traces across policies · no physical hardware',fontsize=16)
for ax in axes.flat:ax.grid(alpha=.15);ax.set_axisbelow(True)
for suffix in ['png','svg']:fig.savefig(ROOT/f'docs/images/evaluation.{suffix}',dpi=170,metadata={'Creator':'ThermalRelay','Date':None} if suffix=='svg' else None)

# Normalize generated SVG whitespace so repeated exports produce reviewable diffs.
svg=ROOT/'docs/images/evaluation.svg'
svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')
