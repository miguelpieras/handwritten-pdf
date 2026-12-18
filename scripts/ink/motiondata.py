"""Shape priors based on human stroke coordinates.
Normalized and adapted from the Unipen train_r01_v07 and PluColl datasets.
Consortium, Unipen (1999), https://doi.org/10.5281/zenodo.1195803 .
Lambert Schomaker, PluColl (1996), https://doi.org/10.5281/zenodo.7894283 .
Both distributed under https://creativecommons.org/licenses/by/4.0/ .
"""
from pathlib import Path
import math,random,json,series
from math import *
pool=json.loads(((Path(__file__).resolve().parents[2]/'assets'/'features.json')).read_text())
ref={}
def geom(cs,wi,bot,top):
    for ch,h in zip(cs,wi):ref[ch]=(h,bot,top)
geom('0123456789',[8.35,5.51,9.21,8.52,9.84,8.73,8.54,9.,8.42,8.09],.118,14.888)
geom('ABCDEFGHIJLMNOPQRSTUVXY',[11.82,10.96,11,11.24,10.37,10.,11.57,11.36,6.53,9.29,9.89,14.99,11.74,11.35,10.29,12,11.33,10.13,12.11,11.76,11.86,11.22,11.58],.048,15.77)
geom('aemnorcusvwxz',[9.5,8.86,14.75,9.85,8.44,7.34,8.6,9.72,7.37,8.55,13.4,8.23,8.94],.056,9.6)
geom('bdhkl',[9.18,9.81,10.19,9.72,4.27],.071,16.98)
geom('t',[7.23],.04,14.59)
geom('gypq',[10.21,9.99,9.26,9.19],-7.71,9.72)
geom('i',[3.54],.02,9.59)
geom('j',[5.68],-7.84,9.55)
geom('f',[8.23],-4.1,16.86)
shift={'1':.11,'0':.41,'2':.12,'6':.31,'8':.35,'9':.39,'7':.15,'3':.12,'i':.05,'t':-1.11,'j':-2.33,'f':-.575,'y':-.67,'l':.09}
def clip(v,m):return min(m,max(-m,v))
preferred={
    'I':[0,2,10,11,12,13,15,17,18,19,21,22],
    'R':[0,1,2,3,4,5,6,8,9,10,11,12,13,14,15,17,18,20,22],
    'N':[i for i in range(31) if i not in (7,8,9,21,24)],
    'q':[i for i in range(39) if i not in (1,5,6,7,10,11,12,13,16,18,19,21,23,36,37,38)],
    '9':[i for i in range(54) if i not in (4,6,8,15,20,26,30,31,43,48,51)],
    'y':[0,1,2,4,9,11,15,16,18,19,20,25,26,27,28,29,30,31],
    'g':[0,1,2,3,4,6,9,10,11,14,15,16,17,18,20,21,22,24,28,29,30,31,34,36,37],
    'a':[i for i in range(48) if i not in (14,19,22,28,42)],
    'f':[0,1,2,3,4,5,6,7,9,10,12,13,14,15,17,18,19,20,22,23,24,25,26,27,29,30,33,34],
    'e':[i for i in range(55) if i not in (8,14,18,21,34,38,39,44,49)],
    's':[i for i in range(47) if i not in (11,15,17,18,28,29,35,38,41,43,44)],
    't':[i for i in range(48) if i not in (8,10,17,21,33,35,37,41)],
    'h':[i for i in range(48) if i not in (16,26,33,35,38,43)],
    'b':[i for i in range(48) if i not in (6,8,9,16,17,29,35,36,42)],
    'G':[0,1,2,3,4,6,7,9,10,11,13,15,16,18,20,21,23,24,26,27,28,29],
    '8':[i for i in range(50) if i not in (1,9,11,13,19,27,28,29,30,33,34,36,37,42,45,46,48,49)],
    '4':[0,3,4,5,6,8,9,10,13,15,17,18,19,20,21,22,23,27,30,31,32,33,35,36,37,38,39]
}
def pick(p,ch,r,seq=None):
    if not hasattr(p,'past'):p.past={}
    pool0=pool[ch][1]
    memory=p.past.setdefault(ch,[])
    valid=seq or preferred.get(ch) or range(len(pool0))
    ks=[k for k in valid if k not in memory]
    k=r.choice(ks or list(valid))
    p.past[ch]=[k]+memory[:min(14,round(len(valid)*.52))]
    return pool0[k]
def form(p,ch,r,slant=0,prose=False,seq=None):
    wd,lo,hi=ref[ch]
    med=pool[ch][0]
    ratio,parts=pick(p,ch,r,seq)
    u=r.uniform
    def g(sigma):return clip(r.gauss(0,sigma),sigma*2.35)
    scale=1+clip((ratio/med-1)*(.461 if ch.isdigit() else .369),.224 if ch.isdigit() else .148)
    if ch.isdigit() or ch=='R':
        if ch in '0189R' and len(parts)>0:
            # Remove the part of the original tilt already represented by the complete number.
            angle0=series.normangle([q for tr in parts for q in tr])*(wd/(hi-lo))
            if ch=='R':angle0-=.013
            if ch=='1':angle0-=.154
            if ch=='9':angle0-=.099
            slant-=clip(angle0*.656,.133)
    h=hi-lo
    wd*=scale
    x0=shift.get(ch,0)+.5*ref[ch][0]*(1-scale)
    ang=slant+g(.037 if ch.isdigit() else .026)
    if prose:
        x0=0.
        h*=1+g(.042)
    yaw=g(.048)
    roll=g(.052)
    slip=g(.134)
    flow=g(.202)
    hum=u(0,6.283)
    res=[]
    for j,path in enumerate(parts):
        phase=u(0,6.28)
        a=[]
        end0=complex(*path[0]);end1=complex(*path[-1])
        radius=abs(end1-end0)
        if ch in '0oO':relax=.6 if radius>.148 else u(.063,.59)
        else:relax=0
        drift=g(.117)
        for t,(x,y) in enumerate(path):
            q=t/(len(path)-1)
            if relax>0 and q>.84:
                add=relax*((q-.84)/.16)**1.37*(end0-end1)
                x+=add.real;y+=add.imag
            v=lo+h*y+flow*sin(x*3.1+phase)+.101*cos(6.7*q+phase)+roll*(x-.35)*wd+drift+slip
            b=x0+x*wd+ang*v+yaw*(1-y)*y*h*2.41+.131*cos(5.3*x+hum)+.176*sin(5.81*q+phase)
            dot=complex(b,v)
            if a and abs(a[-1][0]-dot)<.082 and t<len(path)-1:continue
            a.append((dot,False))
        if a:res.append(a)
    if not prose and ch in 'ij':
        z=complex(1.05+ang*13.9+g(.651),13.85+g(.76))
        res.append([(z,False),(z+complex(u(-.01,1.3),u(.32,1.44)),False)])
    return res
def glyph(p,ch,seq=None):
    p.occidx=getattr(p,'occidx',0)+1
    r=random.Random(13767489*p.seed+p.occidx*380389+p.counttext*1973)
    path=form(p,ch,r,seq=seq)
    return [[(z.real,z.imag,k) for z,k in trail] for trail in path]


def relaxmotion(ch,trail):
    nv=len(trail)
    if nv<5:return trail
    zero=ch in '0Oo'
    circle=ch in '0Oo8'
    sig=1.575 if zero else (1.12 if ch in '3689egabdhqmrsu' else .726)
    sig=max(.48,sig*nv/53)
    endclose=abs(complex(*trail[-1])-complex(*trail[0]))
    rr=ceil(sig*2.7)
    res=[]
    # Smooth involuntary motion from a slow writing tablet. Enforce a
    # compact counter on ovals, retaining the release point and pressure.
    for i,(x,y) in enumerate(trail):
        vs=0j;s=0
        for j in range(i-rr,i+rr+1):
            q=exp(-.5*((i-j)/sig)**2)
            v=complex(*trail[max(0,min(nv-1,j))])
            if zero and endclose<.23:
                off=0
                if j<0:off=complex(*trail[0])-complex(*trail[-1])
                elif j>=nv:off=complex(*trail[-1])-complex(*trail[0])
                v=complex(*trail[j%nv])+off
            vs+=v*q;s+=q
        xo=vs.real/s;yo=vs.imag/s
        if zero:
            tx=xo-.5;ty=yo-.5
            den=max(.337,hypot(tx,ty))
            xa=.5*tx/den+.5;ya=.5*ty/den+.5
            xo=.829*xo+.171*xa
            yo=.829*yo+.171*ya
        res.append((xo,yo))
    return res
for c,(med,items) in pool.items():
    for _,paths in items:
        for i,path in enumerate(paths):paths[i]=relaxmotion(c,path)
