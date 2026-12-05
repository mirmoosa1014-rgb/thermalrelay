"""Single-node lumped RC plant; synthetic parameters, not a hardware model."""
import math

DT=.25
FREQUENCIES=(1.,1.5,2.,2.5,3.)
LIMIT=70.

def number(value,low,high,name):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not low<=value<=high:
        raise ValueError(f'{name} must be a finite number in [{low}, {high}]')
    return value

def integer(value,low,high,name):
    if type(value) is not int or not low<=value<=high:raise ValueError(f'{name} must be an integer in [{low}, {high}]')
    return value

def power(frequency):
    number(frequency,0,3,'frequency')
    return 2. if frequency==0 else 5.+1.4*frequency**3

def advance(temp,ambient,watts,seconds,resistance=1.3,capacitance=10.):
    for v,lo,hi,name in ((temp,-100,300,'temperature'),(ambient,-50,100,'ambient'),(watts,0,100,'power'),(seconds,0,1000,'duration'),(resistance,.1,10,'resistance'),(capacitance,.1,1000,'capacitance')):number(v,lo,hi,name)
    equilibrium=ambient+resistance*watts
    return equilibrium+(temp-equilibrium)*math.exp(-seconds/(resistance*capacitance))
