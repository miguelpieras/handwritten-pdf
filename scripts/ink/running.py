from math import *
import cmath
from motiondata import pool,ref,clip,form
from pathlib import Path
import json,random
pieces=json.loads((Path(__file__).resolve().parents[2]/'assets'/'pairs.json').read_text())
common,freq,shapes=json.loads((Path(__file__).resolve().parents[2]/'assets'/'joins.json').read_text())
latin=str.maketrans('áéíóúüñÁÉÍÓÚÜÑ','aeiouunAEIOUUN')
def bridge(r,a,b,ta,tb):
    d=b-a
    if abs(d)<.83:return []
    k=str(min(4,max(-4,round(3.1*cmath.phase(d)))))
    ys=r.choice(shapes.get(k,shapes['2']))
    # Match the angle of arrival to that of departure, with some
    # carry-over from the curvature of an observed pen transition.
    pts=[]
    for j in (2,4,6,8):
        t=j*.1
        z=a+t*d+d*complex(0,ys[j]*.93)
        tang=a+d*(3*t*t-2*t*t*t)+(ta*t-tb*t*t/(1-t))*(1-t)*(1-t)
        pts.append((.61*z+.39*tang,False))
    return pts
def profile(ps):
    # The ink column occupied at each height of the writing.
    left={};right={}
    for trail in ps:
        for pt,k in trail:
            key=round(pt.imag*1.6)
            if -3<=key<=24:
                left[key]=min(pt.real,left.get(key,10000))
                right[key]=max(pt.real,right.get(key,-10000))
    return left,right
def spacing(right,left,skip):
    lo=-10000
    for j,x in right.items():
        for k in range(-4,5):
            if j+k in left:
                lower=sqrt(max(.0,skip*skip-(k*.62)**2))
                lo=max(lo,x-left[j+k]+lower)
    return lo
def unit(vec):
    return vec/(abs(vec)+1.e-5)
def firstpart(tr):
    return unit(tr[min(len(tr)-1,4)][0]-tr[0][0])
def lastpart(tr):
    return unit(tr[-1][0]-tr[max(0,len(tr)-5)][0])
def running(p,word,s,original,width):
    text=''.join(v[2] for v in word)
    letters=text.translate(latin)
    if any(k not in pool for k in letters):return original,width
    r=random.Random(479*p.seed+p.counttext*66161+word[0][-1]*1599191+len(letters)*15921)
    u=r.uniform
    def g(sigma):return clip(r.gauss(0,sigma),2.21*sigma)
    angle=sum(w[6] for w in word)/len(word)+.023
    if p.num in (11,14):angle=.68*angle+.32*.206
    velocity=g(.055)+.07*sin(p.counttext*.371+1.654)
    pace=1+.184*velocity+g(.026)
    flexibility=u(.51,1.31)
    tilt=angle+g(.031)
    rise=g(.33)
    swell=1+g(.043)
    drift=g(.017)
    res=[];punct=[]
    start=0;offset=0
    prev='';prevright={};extent=0
    oldtip=None
    twin=False
    def doubles(key,tilt):
        group=pieces[key]
        if not hasattr(p,'ligmem'):p.ligmem={}
        used=p.ligmem.get(key,[])
        ix=r.choice([v for v in range(len(group)) if v not in used])
        p.ligmem[key]=[ix]+used[:min(3,len(group)-2)]
        _,split,shape=group[ix]
        sp=tilt+g(.026)
        xp=g(.044);yp=g(.027)
        phase=u(-pi,pi)
        w0=ref[key[0]][0]+ref[key[1]][0]+2.31
        wid=max(x for x,y in shape)
        mag=(1+g(.026))*(.48+.52*w0/wid)
        q=[]
        for j,(x,y) in enumerate(shape):
            a=2*pi*j/(len(shape)-1)
            px=x*mag+sp*y+xp*y*(1-y/15.)+.27*cos(.34*x+phase)
            py=y*(1+yp)+.37*sin(.19*x+phase)+.187*cos(a*1.41+phase)
            q.append((complex(px,py),False))
        return [q]
    for i,c in enumerate(letters):
        if twin:
            twin=False
            continue
        nxt=letters[i+1] if i+1<len(letters) else ''
        tilt=.737*tilt+.263*angle+g(.028 if p.num in (11,14) else .024)
        swell=.749*swell+.251+g(.026)
        rise=.77*rise+g(.252)
        origin=rise-.099*i*drift
        pace=.793*pace+.207+g(.035)
        pairkey=text[i:i+2]
        if pairkey in pieces and pairkey not in {'ba','be','mo','os','ro','am','ru','or'}:
            pr=.801 if len(text)==2 else .661
            if 's' in pairkey:pr=.175
            if text=='de':
                p.last_de=getattr(p,'last_de',0)+1
                pr=1 if p.last_de%3==1 else 0
                if pr==0:flexibility=.34 if p.last_de%3==2 else 1.571
            if pairkey in ('ca','ma','am','em','ec','he','ed','ro','da','re','ol'):pr*=.73
            twin=r.random()<pr
        if twin:paths=doubles(pairkey,tilt)
        else:paths=form(p,c,r,tilt,True)
        xbias=g(.061);ybias=g(.064)
        s0=1+g(.077)
        # The body of letters in a run shares its x-height. Stems and
        # lower loops change length and curve with speed.
        def scale(z):
            y=(z.imag*swell+origin+ybias*z.real*.37+(s0-1)*(min(0,z.imag)+max(.0,z.imag-10.23)))
            return complex(z.real*pace+xbias*z.imag*(1-z.imag/14),y)
        ps=[[(scale(z),j) for z,j in tr] for tr in paths if len(tr)>=2]
        if not ps:return original,width
        if c in 'ft' and len(ps)>1 and max(z.imag for z,k in ps[0])-min(z.imag for z,k in ps[0])<7.8:ps=ps[::-1]
        letter=ps if c not in 'ft' else [ps[0]]
        xl=min(z.real for t in letter for z,_ in t)
        xr=max(z.real for t in letter for z,_ in t)
        left,right=profile(letter)
        pair=prev+c
        joint=(bool(prev) and prev.islower() and c.islower() and
               oldtip is not None and r.random()<min(.917,1.123*flexibility*freq.get(pair,common.get(prev,.5))))
        if not prev:shift=-xl
        else:
            gap=u(2.64,3.79) if not joint else u(2.31,3.127)
            if prev.isupper():gap+=u(.115,1.512)
            if c in 'tif':gap+=.54
            if prev in 'ft':gap+=.41
            if prev=='r' and c in 'lfgd':gap-=.174
            target=spacing(prevright,left,gap)
            # If no corresponding height exists, leave a small space.
            shift=max(target,extent-xl-6.49)
            shift=min(shift,extent-xl+4.27)
        nxtps=[[(z+shift,k) for z,k in tr] for tr in ps]
        primary=nxtps[0]
        if joint:
            last=res[-1]
            start=primary[0][0]
            prevend=last[-1][0]
            da=lastpart(last)
            db=firstpart(primary)
            if c in 'adcgoq' and prevend.imag<4.4 and db.imag>-.31:
                # Climb the outer edge, roll at the shoulder and
                # come back down. This is a true change of direction.
                stop=min(range(min(1+len(primary)//2,21)),key=lambda ix:abs(primary[ix][0]-complex(xl+shift,6.52+rise)))
                if stop>3 and primary[stop][0].imag>4.27 and primary[stop][0].real<start.real-.33:
                    down=primary[:stop+1]
                    vt=complex(u(-.67,.08),u(.19,.62))
                    ascent=[(z+(1-j/(stop+1))*vt,False) for j,(z,kk) in enumerate(down[::-1])]
                    primary=ascent[:-1]+[(start,True)]+primary[1:]
                    start=primary[0][0];db=firstpart(primary)
            delta=start-prevend
            d=abs(delta)
            route=unit(delta)
            projection=(route*da.conjugate()).real
            join=(
                .43<delta.real<10.36 and d<14.71 and delta.imag>-2.23 and
                not(prev in 'vgd' and da.real<-.56) and
                projection>-.43 and
                (prevend.real>extent-5.64 or da.real>.64) and
                start.real<xl+shift+6.79 and prevend.imag<11.21)
            if c in 'tbhflp' and start.imag>12.01:join=False
            if c in 's' and db.real<.14:join=False
            if d>5.33 and projection<-.073:join=False
            if join:
                ta=da*min(1.132*d,5.793)
                tb=db*min(1.04*d,5.1)
                if (db.conjugate()*route).real<0:tb=route*1.3
                last+=bridge(r,prevend,start,ta,tb)
                last+=primary
                res+=nxtps[1:]
            else:res+=nxtps
        else:res+=nxtps
        if c in 'ft' and len(nxtps)>1:
            punct+=res[-(len(nxtps)-1):]
            del res[-(len(nxtps)-1):]
        oldtip=res[-1][-1][0]
        prevright={k:x+shift for k,x in right.items()}
        extent=xr+shift
        prev=pairkey[1] if twin else c
        # Dot the i, then cross the t after writing the body of the word.
        center=(xl+xr)*.5+shift
        if c in 'ij' and text[i]!='í':
            highest=max((z for z,k in nxtps[0]),key=lambda v:v.imag)
            d=highest+complex(3.89*tilt+g(.873),u(3.24,4.946))
            punct.append([(d,False),(d+complex(u(-.39,1.1),u(.21,1.19)),False)])
        if text[i] in 'áéíóúÁÉÍÓÚ':
            h0=12.4+origin+g(.5)+(6 if c.isupper() else 0)
            z=complex(center+tilt*7-u(.91,2.3),h0)
            punct.append([(z,False),(z+complex(u(2.36,5.2),u(1.82,3.61)),False)])
        if text[i] in 'ñÑ':
            z=complex(center+tilt*7-4.1,(18.5 if c.isupper() else 12.7)+origin+g(.44))
            punct.append([(z+t,False) for t in [0,2.1+1.2j,5.2+.22j,8.3+1.21j]])
        if text[i] in 'üÜ':
            z=complex(center+tilt*7-2.67,(18.72 if c.isupper() else 13.71)+origin+g(.35))
            for t in [0,5.45]:punct.append([(z+t,False),(z+t+.7+.72j,False)])
    allp=res+punct
    ax=min(z.real for tr in allp for z,k in tr)
    bx=max(z.real for tr in allp for z,k in tr)
    sh=(bx-ax)*s*.1
    ss=(s+sum(v[4] for v in word)/len(word))*.5
    scale0=min(1.098,max(.823,(width/sh)**.637))
    sy=ss/10*(1+g(.031))
    def point(z):
        tx=z.real-ax
        return complex(tx*.1*s*scale0,sy*(z.imag+drift*(tx-.54*(bx-ax))))
    return [[(point(z),k) for z,k in tr] for tr in allp],sh*scale0
